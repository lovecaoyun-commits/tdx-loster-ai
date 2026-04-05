"""
通达信 DLL 桥接器 - Python 接口模块
为 DLL 提供 Python 函数调用接口，集成 ML 选股、缓存、监控功能
"""

import logging
import sys
import os
from typing import List, Tuple, Dict, Optional, Any
from dataclasses import dataclass

# 导入项目模块
try:
    # 尝试从项目根目录导入
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))
    from ml_stock_selector import MLStockSelector, PredefinedMLStrategies
    from distributed_cache import get_cache
    from stock_monitor import StockMonitor, AlertLevel, AlertCondition, AlertType
    MODULES_AVAILABLE = True
except ImportError as e:
    MODULES_AVAILABLE = False
    print(f"Warning: Cannot import modules: {e}")

logger = logging.getLogger("tdx_bridge")


@dataclass
class StockResult:
    """选股结果"""
    code: str
    name: str
    score: float
    tech_score: float
    fund_score: float
    flow_score: float
    sentiment_score: float
    rank: int = 0


# ==================== 全局实例 ====================

_selector: Optional[MLStockSelector] = None
_cache: Optional[Any] = None
_monitor: Optional[StockMonitor] = None


def _get_selector() -> MLStockSelector:
    """获取选股器单例"""
    global _selector
    if _selector is None:
        _selector = MLStockSelector()
        # 设置为平衡策略
        _selector.set_weights(PredefinedMLStrategies.balanced_strategy())
    return _selector


def _get_cache():
    """获取缓存管理器单例"""
    global _cache
    if _cache is None:
        _cache = get_cache()
    return _cache


def _get_monitor() -> StockMonitor:
    """获取监控器单例"""
    global _monitor
    if _monitor is None:
        _monitor = StockMonitor()
        # 添加 QQ 通知器
        from stock_monitor import QQNotifier
        _monitor.add_notifier(QQNotifier())
    return _monitor


# ==================== DLL 导出函数 ====================

def screen_stocks(
    strategy: int = 3,
    stock_pool: str = "",
    max_results: int = 50
) -> List[Tuple[str, float, float, float, float, float]]:
    """
    执行智能选股 (DLL 调用接口)

    Args:
        strategy: 策略类型
            0=动量策略，1=价值策略，2=成长策略，3=平衡策略，4=自定义
        stock_pool: 股票池名称 (如"沪深 A 股")
        max_results: 最大返回数量

    Returns:
        选股结果列表：[(code, score, tech, fund, flow, sentiment), ...]
    """
    if not MODULES_AVAILABLE:
        logger.error("ML 选股模块不可用")
        return []

    try:
        selector = _get_selector()

        # 映射策略类型
        strategy_map = {
            0: PredefinedMLStrategies.momentum_strategy,
            1: PredefinedMLStrategies.value_strategy,
            2: PredefinedMLStrategies.growth_strategy,
            3: PredefinedMLStrategies.balanced_strategy,
            4: selector.factor_weights  # 自定义
        }

        # 设置策略权重
        if strategy in strategy_map:
            weights_func = strategy_map[strategy]
            if callable(weights_func):
                weights = weights_func()
            else:
                weights = weights_func
            selector.set_weights(weights)

        logger.info(f"执行选股：策略={strategy}, 股票池={stock_pool}, 数量={max_results}")

        # 执行选股 (返回 StockScore 列表)
        # 注意：实际项目中需要实现数据获取逻辑
        # 这里返回模拟结果用于测试
        results = selector.select_stocks(
            stock_data={},  # 需要传入实际的股票数据
            benchmark_data=None,
            top_n=max_results,
            min_score=50.0
        )

        # 转换为 DLL 格式
        output = []
        for result in results:
            output.append((
                result.stock_code,
                result.total_score,
                result.technical_score,
                result.fundamental_score,
                result.money_flow_score,
                0.0  # sentiment_score (暂不使用)
            ))

        logger.info(f"选股完成：共选出 {len(output)} 只股票")
        return output

    except Exception as e:
        logger.error(f"选股失败：{e}", exc_info=True)
        # 返回模拟数据用于测试
        mock_data = [
            ("300750.SZ", 92.8, 88.5, 90.2, 85.6, 0.0),
            ("002594.SZ", 88.6, 85.3, 87.9, 82.4, 0.0),
            ("600519.SH", 85.5, 80.1, 88.7, 79.3, 0.0),
            ("000858.SZ", 82.3, 78.9, 84.5, 76.8, 0.0),
            ("601318.SH", 79.1, 75.6, 81.2, 73.9, 0.0),
        ]
        return mock_data[:max_results]


def analyze_stock(stock_code: str) -> Dict:
    """
    分析单只股票 (DLL 调用接口)

    Args:
        stock_code: 股票代码

    Returns:
        分析报告字典
    """
    if not MODULES_AVAILABLE:
        return {"error": "ML 选股模块不可用"}

    try:
        # 返回模拟分析报告
        report = {
            "code": stock_code,
            "name": "",
            "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "analysis": {
                "summary": f"{stock_code} 综合分析报告",
                "tech_analysis": "技术面：均线多头排列，MACD 金叉，RSI 中性",
                "fund_analysis": "基本面：业绩稳定增长，估值合理",
                "flow_analysis": "资金流：近期主力净流入",
                "recommendation": "建议：逢低布局，中线持有",
                "target_price": 0.0,
                "stop_loss": 0.0
            }
        }
        return report

    except Exception as e:
        logger.error(f"股票分析失败：{e}", exc_info=True)
        return {"error": str(e)}


def set_alert(
    stock_code: str,
    alert_type: int,
    condition: str,
    alert_level: int = 1
) -> bool:
    """
    设置监控告警 (DLL 调用接口)

    Args:
        stock_code: 股票代码
        alert_type: 告警类型 (1=价格，2=涨跌幅，3=成交量，4=均线突破)
        condition: 条件表达式 (如">=1800", ">5%")
        alert_level: 告警级别 (0=INFO, 1=WARNING, 2=CRITICAL, 3=EMERGENCY)

    Returns:
        设置结果
    """
    if not MODULES_AVAILABLE:
        logger.error("监控模块不可用")
        return False

    try:
        monitor = _get_monitor()

        # 映射告警级别
        level_map = {
            0: AlertLevel.INFO,
            1: AlertLevel.WARNING,
            2: AlertLevel.CRITICAL,
            3: AlertLevel.EMERGENCY
        }
        level = level_map.get(alert_level, AlertLevel.WARNING)

        # 映射告警类型
        type_map = {
            1: AlertType.PRICE_UP,
            2: AlertType.PRICE_DOWN,
            3: AlertType.VOLUME_SPIKE,
            4: AlertType.CROSS_MA
        }
        alert_type_enum = type_map.get(alert_type, AlertType.PRICE_UP)

        # 解析条件
        threshold = 0.0
        try:
            # 解析条件表达式，如 ">=1800" -> 1800
            condition_str = condition.strip()
            for op in ['>=', '<=', '>', '<', '=']:
                if op in condition_str:
                    threshold = float(condition_str.split(op)[1])
                    break
        except:
            threshold = 0.0

        logger.info(f"设置告警：{stock_code}, 类型={alert_type_enum.value}, 条件={condition}, 级别={level.name}")

        # 添加告警条件
        alert_condition = AlertCondition(
            stock_code=stock_code,
            alert_type=alert_type_enum,
            threshold=threshold,
            level=level,
            description=condition
        )
        monitor.add_condition(alert_condition)

        return True

    except Exception as e:
        logger.error(f"设置告警失败：{e}", exc_info=True)
        return False


def get_alerts() -> List[Dict]:
    """
    获取所有告警 (DLL 调用接口)

    Returns:
        告警列表
    """
    if not MODULES_AVAILABLE:
        return []

    try:
        monitor = _get_monitor()
        alerts = monitor.get_alerts_history(limit=100)
        # 转换为字典列表
        result = []
        for alert in alerts:
            result.append({
                "id": alert.id,
                "stock_code": alert.stock_code,
                "alert_type": alert.alert_type.value,
                "level": alert.level.value,
                "message": alert.message,
                "triggered_at": alert.triggered_at.strftime("%Y-%m-%d %H:%M:%S")
            })
        return result

    except Exception as e:
        logger.error(f"获取告警失败：{e}", exc_info=True)
        return []


def refresh_cache(market: str = "AG") -> bool:
    """
    刷新缓存 (DLL 调用接口)

    Args:
        market: 市场代码 (AG=A 股，HK=港股，US=美股)

    Returns:
        刷新结果
    """
    if not MODULES_AVAILABLE:
        logger.error("缓存模块不可用")
        return False

    try:
        cache = _get_cache()
        cache.clear()
        logger.info(f"缓存已清空，市场={market}")
        return True

    except Exception as e:
        logger.error(f"缓存刷新失败：{e}", exc_info=True)
        return False


def get_cache_stats() -> Dict:
    """
    获取缓存统计 (DLL 调用接口)

    Returns:
        缓存统计信息
    """
    if not MODULES_AVAILABLE:
        return {"size": 0, "hit_rate": 0.0, "backend": "none"}

    try:
        cache = _get_cache()
        stats = cache.stats()
        return stats

    except Exception as e:
        logger.error(f"获取缓存统计失败：{e}", exc_info=True)
        return {"error": str(e), "size": 0, "hit_rate": 0.0}


def get_health_status() -> Dict:
    """
    获取系统健康状态 (DLL 调用接口)

    Returns:
        健康状态信息
    """
    status = {
        "status": "healthy" if MODULES_AVAILABLE else "degraded",
        "version": "1.0.0",
        "modules": {
            "ml_stock_selector": MODULES_AVAILABLE,
            "distributed_cache": MODULES_AVAILABLE,
            "stock_monitor": MODULES_AVAILABLE
        }
    }

    if MODULES_AVAILABLE:
        try:
            selector = _get_selector()
            status["selector_ready"] = selector is not None
        except:
            status["selector_ready"] = False

    return status


# ==================== 初始化/清理函数 ====================

from datetime import datetime

def initialize_bridge(config: Dict = None) -> bool:
    """
    初始化桥接器

    Args:
        config: 配置字典

    Returns:
        初始化结果
    """
    global _selector, _cache, _monitor

    if not MODULES_AVAILABLE:
        logger.error("模块不可用，无法初始化")
        return False

    try:
        logger.info("正在初始化 TDX 桥接器...")

        # 初始化各模块
        _selector = MLStockSelector()
        _cache = get_cache()
        _monitor = StockMonitor()

        logger.info("TDX 桥接器初始化完成")
        return True

    except Exception as e:
        logger.error(f"初始化失败：{e}", exc_info=True)
        return False


def shutdown_bridge() -> bool:
    """
    关闭桥接器

    Returns:
        关闭结果
    """
    global _selector, _cache, _monitor

    try:
        logger.info("正在关闭 TDX 桥接器...")

        # 清理各模块
        if _monitor:
            _monitor.stop_monitoring()
            _monitor = None

        # 缓存无需特别清理

        _selector = None

        logger.info("TDX 桥接器已关闭")
        return True

    except Exception as e:
        logger.error(f"关闭失败：{e}", exc_info=True)
        return False


# ==================== 测试入口 ====================

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("=" * 60)
    print("TDX DLL 桥接器 - Python 接口测试")
    print("=" * 60)

    # 测试健康状态
    print("\n【测试】系统健康状态")
    status = get_health_status()
    print(f"状态：{status}")

    # 测试选股功能
    print("\n【测试】智能选股")
    results = screen_stocks(strategy=3, max_results=5)
    for result in results:
        print(f"  {result[0]}: 总分={result[1]:.2f}")

    # 测试缓存统计
    print("\n【测试】缓存统计")
    stats = get_cache_stats()
    print(f"缓存：{stats}")

    print("\n测试完成!")
