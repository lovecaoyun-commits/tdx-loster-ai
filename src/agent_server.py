"""
通达信 Agent Server
提供 HTTP 和 WebSocket API 接口
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Union
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import uvicorn

from .tdx_connector import get_connector, TdxConnector
from .redis_cache import get_cache, RedisCache, cache_result_async
from .stock_screener import StockScreener, StockCondition, IndicatorType, ConditionType, create_screener
from .backtester import Backtester, BacktestConfig, BacktestResult, quick_backtest
from .block_flow_analyzer import BlockCapitalFlowAnalyzer, BlockType, FlowAnalysis, get_hot_blocks
from .ai_stock_screener import AIStockScreener, ModelType, AISelectionResult, ai_select_stocks
from .distributed import DistributedScheduler, TaskPriority
from .user_api import router as user_router
from .plugin_api import router as plugin_router
from .database import engine, Base

# 创建数据库表
Base.metadata.create_all(bind=engine)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="通达信 - LOSter AI Agent",
    description="TongDaXin - LOSter AI Integration Service",
    version="1.0.0"
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局连接器
connector: Optional[TdxConnector] = None
cache: Optional[RedisCache] = None
screener: Optional[StockScreener] = None

# WebSocket 连接管理
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket 连接已建立，当前连接数：{len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket 连接已断开，当前连接数：{len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """广播消息给所有连接的客户端"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"发送消息失败：{e}")
                disconnected.append(connection)

        # 清理断开的连接
        for conn in disconnected:
            self.disconnect(conn)

manager = ConnectionManager()

# 注册用户管理路由
app.include_router(user_router)

# 注册插件市场路由
app.include_router(plugin_router)

# 挂载静态文件 (Web 控制台)
static_dir = Path(__file__).parent.parent / "web" / "dist"
if static_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(static_dir / "assets")), name="assets")

    @app.get("/")
    async def serve_spa():
        """提供 SPA 前端页面"""
        return FileResponse(str(static_dir / "index.html"))

    @app.get("/login")
    async def serve_login():
        """提供登录页面"""
        return FileResponse(str(static_dir / "index.html"))


# ============== 数据模型 ==============

class QuoteRequest(BaseModel):
    """行情请求"""
    stock_code: str = Field(..., description="股票代码，如 600519.SH")
    fields: Optional[List[str]] = Field(default=None, description="字段列表")

class KlineRequest(BaseModel):
    """K 线请求"""
    stock_list: List[str] = Field(..., description="股票代码列表")
    period: str = Field(default="1d", description="K 线周期")
    start_time: Optional[str] = Field(default="", description="开始时间")
    end_time: Optional[str] = Field(default="", description="结束时间")
    count: int = Field(default=-1, description="获取数量")
    dividend_type: str = Field(default="none", description="复权类型")
    fields: Optional[List[str]] = Field(default=None, description="字段列表")

class StockInfoRequest(BaseModel):
    """股票信息请求"""
    stock_code: str = Field(..., description="股票代码")
    fields: Optional[List[str]] = Field(default=None, description="字段列表")

class WarnRequest(BaseModel):
    """预警请求"""
    stock_list: List[str] = Field(..., description="股票代码列表")
    price_list: List[float] = Field(..., description="价格列表")
    reason: Optional[str] = Field(default="", description="预警原因")

class ScreenCondition(BaseModel):
    """选股条件"""
    indicator: str = Field(..., description="指标类型 (price/volume/change/ma/ema/macd/kdj/rsi/boll)")
    condition: str = Field(..., description="条件类型 (>/</=/>=/<=/cross_above/cross_below/continuous_increase/continuous_decrease/between)")
    value: Union[float, int, List[float]] = Field(..., description="比较值")
    period: int = Field(default=1, description="周期")
    extra_params: Dict = Field(default_factory=dict, description="额外参数")

class ScreenRequest(BaseModel):
    """条件选股请求"""
    stock_pool: List[str] = Field(default=[], description="股票池代码列表")
    conditions: List[ScreenCondition] = Field(..., description="选股条件列表")
    strategy: Optional[str] = Field(default=None, description="预定义策略名称")
    max_results: int = Field(default=100, description="最大结果数量")

class CacheStatsRequest(BaseModel):
    """缓存统计请求"""
    pass


# ============== API 接口 ==============

@app.on_event("startup")
async def startup_event():
    """启动时初始化连接器和缓存"""
    global connector, cache, screener
    connector = get_connector()
    cache = get_cache()

    # 初始化 Redis 连接
    if cache and cache.config:
        await cache.connect_async()

    screener = StockScreener(data_provider=connector)
    logger.info("Agent 服务启动完成 (Redis 缓存：" + ("已启用" if cache and cache.async_connected else "未启用") + ")")

@app.on_event("shutdown")
async def shutdown_event():
    """关闭时清理资源"""
    global connector, cache
    if connector:
        connector.close()
    if cache:
        await cache.disconnect_async()
    logger.info("Agent 服务已关闭")

@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "通达信 - LOSter AI Agent",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "tdx_connected": connector.initialized if connector else False
    }

@app.post("/api/quote")
async def get_quote(request: QuoteRequest):
    """获取实时行情"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        result = connector.get_market_snapshot(
            stock_code=request.stock_code,
            field_list=request.fields
        )
        return {
            "success": True,
            "data": result,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"获取行情失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/kline")
async def get_kline(request: KlineRequest):
    """获取 K 线数据"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        result = connector.get_market_data(
            stock_list=request.stock_list,
            period=request.period,
            start_time=request.start_time,
            end_time=request.end_time,
            count=request.count,
            dividend_type=request.dividend_type,
            field_list=request.fields
        )
        return {
            "success": True,
            "data": result,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"获取 K 线数据失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/stock-info")
async def get_stock_info(request: StockInfoRequest):
    """获取股票信息"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        result = connector.get_stock_info(
            stock_code=request.stock_code,
            field_list=request.fields
        )
        return {
            "success": True,
            "data": result,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"获取股票信息失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/warn")
async def send_warn(request: WarnRequest):
    """发送预警"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        result = connector.send_warn(
            stock_list=request.stock_list,
            price_list=request.price_list,
            reason=request.reason
        )
        return {
            "success": True,
            "data": result,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"发送预警失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/cache/refresh")
async def refresh_cache(market: str = "AG"):
    """刷新行情缓存"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        result = connector.refresh_cache(market=market)
        return {
            "success": True,
            "data": result,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"刷新缓存失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== Redis 缓存 API ==============

@app.get("/api/cache/stats")
async def get_cache_stats():
    """获取缓存统计信息"""
    try:
        if not cache or not cache.connected:
            raise HTTPException(status_code=503, detail="Redis 缓存未启用")

        stats = cache.get_stats()
        return {
            "success": True,
            "data": stats,
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取缓存统计失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/cache/clear")
async def clear_cache():
    """清空缓存"""
    try:
        if not cache or not cache.connected:
            raise HTTPException(status_code=503, detail="Redis 缓存未启用")

        cache.clear_all()
        return {
            "success": True,
            "message": "缓存已清空",
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"清空缓存失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 条件选股 API ==============

@app.post("/api/screen")
async def screen_stocks(request: ScreenRequest):
    """条件选股"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        # 创建选股器
        screener = StockScreener(data_provider=connector)

        # 设置股票池
        if request.stock_pool:
            screener.set_stock_pool(request.stock_pool)
        else:
            # 默认使用沪深 A 股
            screener.set_stock_pool([])  # TODO: 获取全部 A 股列表

        # 添加条件
        if request.strategy:
            # 使用预定义策略
            conditions = []
            if request.strategy == "golden_cross":
                conditions = [
                    StockCondition(
                        indicator=IndicatorType.MA,
                        condition=ConditionType.CROSS_ABOVE,
                        value=0,
                        period=5,
                        extra_params={"cross_ma": 20}
                    )
                ]
            elif request.strategy == "low_kdj":
                conditions = [
                    StockCondition(
                        indicator=IndicatorType.KDJ,
                        condition=ConditionType.LESS,
                        value=20,
                        period=1,
                        extra_params={"kdj_line": "k"}
                    )
                ]
            elif request.strategy == "volume_surge":
                conditions = [
                    StockCondition(
                        indicator=IndicatorType.VOLUME,
                        condition=ConditionType.GREATER_EQUAL,
                        value=2.0,
                        period=1,
                        extra_params={"volume_ratio": "5MA"}
                    )
                ]

            for cond in conditions:
                screener.add_condition(cond)
        else:
            # 使用自定义条件
            for cond in request.conditions:
                stock_cond = StockCondition(
                    indicator=IndicatorType(cond.indicator),
                    condition=ConditionType(cond.condition),
                    value=cond.value,
                    period=cond.period,
                    extra_params=cond.extra_params
                )
                screener.add_condition(stock_cond)

        # 执行选股
        results = screener.screen()

        # 限制结果数量
        if len(results) > request.max_results:
            results = results[:request.max_results]

        return {
            "success": True,
            "data": {
                "count": len(results),
                "results": [
                    {
                        "stock_code": r.stock_code,
                        "stock_name": r.stock_name,
                        "match_time": r.match_time,
                        "current_price": r.current_price,
                        "change_percent": r.change_percent,
                        "volume": r.volume,
                        "amount": r.amount,
                        "matched_conditions": r.matched_conditions,
                        "score": r.score
                    }
                    for r in results
                ]
            },
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"条件选股失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/screen/strategies")
async def get_strategies():
    """获取预定义选股策略列表"""
    strategies = [
        {
            "name": "golden_cross",
            "description": "金叉策略 - 5 日均线上穿 20 日均线",
            "risk": "中风险"
        },
        {
            "name": "low_kdj",
            "description": "KDJ 低位策略 - K 值<20，超卖区域",
            "risk": "低风险"
        },
        {
            "name": "high_rsi",
            "description": "RSI 强势策略 - RSI>70，超买区域",
            "risk": "高风险"
        },
        {
            "name": "volume_surge",
            "description": "放量策略 - 成交量是 5 日均量的 2 倍以上",
            "risk": "中风险"
        },
        {
            "name": "continuous_increase",
            "description": "连续上涨策略 - 连续 3 天上涨",
            "risk": "低风险"
        },
        {
            "name": "boll_breakout",
            "description": "布林带突破策略 - 股价上穿布林上轨",
            "risk": "高风险"
        }
    ]
    return {
        "success": True,
        "data": strategies,
        "timestamp": datetime.now().isoformat()
    }


# ============== WebSocket 接口 ==============

@app.websocket("/ws/quote")
async def websocket_quote(websocket: WebSocket):
    """实时行情 WebSocket"""
    await manager.connect(websocket)
    try:
        while True:
            # 保持连接，等待客户端消息
            data = await websocket.receive_text()
            try:
                request = json.loads(data)
                stock_code = request.get("stock_code")
                if stock_code and connector:
                    result = connector.get_market_snapshot(stock_code=stock_code)
                    await websocket.send_json({
                        "type": "quote",
                        "data": result,
                        "timestamp": datetime.now().isoformat()
                    })
            except json.JSONDecodeError:
                await websocket.send_text("Invalid JSON")
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.websocket("/ws/trade")
async def websocket_trade(websocket: WebSocket):
    """交易信号 WebSocket"""
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # 处理交易信号请求
            await websocket.send_json({
                "type": "trade_signal",
                "message": "Trade signal service ready",
                "timestamp": datetime.now().isoformat()
            })
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ============== 策略回测 API ==============

class BacktestRequest(BaseModel):
    """回测请求"""
    strategy: str = Field(..., description="策略名称")
    start_date: str = Field(..., description="开始日期 YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期 YYYY-MM-DD")
    initial_capital: float = Field(default=100000.0, description="初始资金")
    commission_rate: float = Field(default=0.0003, description="佣金费率")
    stop_loss: float = Field(default=0.05, description="止损比例")
    take_profit: float = Field(default=0.20, description="止盈比例")
    holding_period: int = Field(default=5, description="持仓周期")


@app.post("/api/backtest")
async def run_backtest(request: BacktestRequest):
    """执行策略回测"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        # 创建回测配置
        config = BacktestConfig(
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            commission_rate=request.commission_rate,
            stop_loss=request.stop_loss,
            take_profit=request.take_profit,
            holding_period=request.holding_period
        )

        # 执行回测
        result = quick_backtest(
            strategy=request.strategy,
            start_date=request.start_date,
            end_date=request.end_date,
            data_provider=connector,
            initial_capital=request.initial_capital
        )

        return {
            "success": True,
            "data": result.to_dict(),
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"回测失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 板块资金流 API ==============

class BlockFlowRequest(BaseModel):
    """板块资金流请求"""
    block_type: str = Field(default="all", description="板块类型 (all/industry/concept)")
    date: Optional[str] = Field(default=None, description="日期")


@app.post("/api/block/flow")
async def get_block_flow(request: BlockFlowRequest):
    """获取板块资金流向"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        analyzer = BlockCapitalFlowAnalyzer(connector)

        if request.block_type == "industry":
            result = analyzer.analyze_industry_flow()
        elif request.block_type == "concept":
            result = analyzer.analyze_concept_flow()
        else:
            analysis = analyzer.analyze_flow(request.date)
            result = {
                "date": analysis.date,
                "flow_trend": analysis.flow_trend,
                "main_direction": analysis.main_direction,
                "total_net_inflow": analysis.total_main_net_inflow,
                "hot_blocks": [{"name": b.block_name, "score": b.composite_score} for b in analysis.hot_blocks[:10]]
            }

        return {
            "success": True,
            "data": result,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取板块资金流失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/block/hot")
async def get_hot_blocks_api(top_n: int = 10):
    """获取热门板块"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        from .block_flow_analyzer import get_hot_blocks as get_hot_blocks_func
        blocks = get_hot_blocks_func(top_n, connector)

        return {
            "success": True,
            "data": [
                {
                    "rank": b.rank_by_flow,
                    "block_name": b.block_name,
                    "composite_score": b.composite_score,
                    "flow_score": b.flow_score
                }
                for b in blocks
            ],
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取热门板块失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== AI 智能选股 API ==============

class AISelectRequest(BaseModel):
    """AI 选股请求"""
    top_n: int = Field(default=20, description="返回股票数量")
    min_score: float = Field(default=70, description="最低评分")
    model_type: str = Field(default="multi_factor", description="模型类型")
    stock_pool: Optional[List[str]] = Field(default=None, description="股票池")


@app.post("/api/ai/select")
async def ai_select_stocks(request: AISelectRequest):
    """AI 智能选股"""
    try:
        if not connector:
            raise HTTPException(status_code=503, detail="连接器未初始化")

        model_type = ModelType(request.model_type)

        screener = AIStockScreener(connector)
        result = screener.select_stocks(
            stock_pool=request.stock_pool,
            top_n=request.top_n,
            min_score=request.min_score,
            model_type=model_type
        )

        return {
            "success": True,
            "data": {
                "date": result.date,
                "model_type": result.model_type.value,
                "total_stocks": result.total_stocks,
                "avg_score": result.avg_score,
                "top_stocks": [
                    {
                        "rank": s.rank,
                        "stock_code": s.stock_code,
                        "stock_name": s.stock_name,
                        "total_score": s.total_score,
                        "signal": s.signal.value,
                        "technical_score": s.technical_score,
                        "flow_score": s.flow_score
                    }
                    for s in result.top_stocks
                ],
                "sector_distribution": result.sector_distribution,
                "risk_analysis": result.risk_analysis,
                "strategy_suggestion": result.strategy_suggestion
            },
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"AI 选股失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 分布式任务 API ==============

class SubmitTaskRequest(BaseModel):
    """提交任务请求"""
    task_type: str = Field(..., description="任务类型 (backtest/screen/flow)")
    params: Dict = Field(..., description="任务参数")
    priority: str = Field(default="normal", description="优先级")
    timeout: int = Field(default=300, description="超时时间")


@app.post("/api/task/submit")
async def submit_task(request: SubmitTaskRequest):
    """提交分布式任务"""
    try:
        scheduler = DistributedScheduler()

        priority_map = {
            "low": TaskPriority.LOW,
            "normal": TaskPriority.NORMAL,
            "high": TaskPriority.HIGH,
            "urgent": TaskPriority.URGENT
        }
        priority = priority_map.get(request.priority.lower(), TaskPriority.NORMAL)

        task_id = scheduler.submit_task(
            task_type=request.task_type,
            params=request.params,
            priority=priority,
            timeout=request.timeout
        )

        return {
            "success": True,
            "task_id": task_id,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"提交任务失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/task/status/{task_id}")
async def get_task_status(task_id: str):
    """获取任务状态"""
    try:
        scheduler = DistributedScheduler()
        status = scheduler.get_task_status(task_id)

        if not status:
            raise HTTPException(status_code=404, detail="任务不存在")

        return {
            "success": True,
            "data": status,
            "timestamp": datetime.now().isoformat()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取任务状态失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/task/stats")
async def get_task_stats():
    """获取任务统计"""
    try:
        scheduler = DistributedScheduler()
        stats = scheduler.get_queue_stats()

        return {
            "success": True,
            "data": stats,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取任务统计失败：{e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 命令行入口 ==============

def main():
    """启动服务器"""
    uvicorn.run(
        "src.agent_server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )

if __name__ == "__main__":
    main()
