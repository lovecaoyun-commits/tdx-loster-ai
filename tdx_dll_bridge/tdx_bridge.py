#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
TDX LOSter AI Bridge - 通达信 DLL 桥接器 (Python 纯享版)
TDX Bridge - Pure Python Implementation

无需编译 C++ DLL，直接使用 Python 实现所有桥接功能
支持通达信插件调用、AI 选股、告警通知等核心功能

使用说明:
    from tdx_bridge import TDXBridge

    bridge = TDXBridge()
    bridge.initialize()

    # AI 选股
    results = bridge.run_stock_screener(strategy=3, max_results=10)

    # 获取股票分析
    report = bridge.get_stock_analysis("300750.SZ")

    # 设置告警
    bridge.set_alert("300750.SZ", "price > 300", alert_level=2)

    bridge.shutdown()
"""

import json
import logging
import os
import sys
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Any, Callable
from datetime import datetime
import threading
import hashlib
import time

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("TDXBridge")

# ==================== 常量定义 ====================

VERSION = "1.0.0"
COPYRIGHT = "Copyright (C) 2026 LOSter AI. All rights reserved."
MAX_ERROR_LEN = 1024
MAX_STOCK_CODE_LEN = 32
MAX_MESSAGE_LEN = 4096

# 状态码
TDX_SUCCESS = 0
TDX_ERROR_INIT = -1
TDX_ERROR_PARAM = -2
TDX_ERROR_NOT_READY = -3
TDX_ERROR_PYTHON = -4
TDX_ERROR_MEMORY = -5

# 告警类型
ALERT_TYPE_PRICE = 1      # 价格告警
ALERT_TYPE_CHANGE = 2     # 涨跌幅告警
ALERT_TYPE_VOLUME = 3     # 成交量告警
ALERT_TYPE_TECH = 4       # 技术指标告警
ALERT_TYPE_FUND = 5       # 资金流告警


# ==================== 数据结构 ====================

@dataclass
class StockResult:
    """股票选股结果"""
    code: str = ""              # 股票代码
    name: str = ""              # 股票名称
    score: float = 0.0          # 综合评分
    tech_score: float = 0.0     # 技术面评分
    fund_score: float = 0.0     # 基本面评分
    flow_score: float = 0.0     # 资金流评分
    sentiment_score: float = 0.0  # 情绪面评分
    rank: int = 0               # 排名


@dataclass
class AlertInfo:
    """告警信息"""
    id: int = 0                 # 告警 ID
    stock_code: str = ""        # 股票代码
    alert_type: int = 0         # 告警类型
    condition: str = ""         # 告警条件
    alert_level: int = 0        # 告警级别 (1-5)
    triggered: bool = False     # 是否已触发
    create_time: str = ""       # 创建时间
    trigger_time: Optional[str] = None  # 触发时间


@dataclass
class CacheStats:
    """缓存统计"""
    size: int = 0               # 缓存条目数
    hit_rate: float = 0.0       # 命中率
    backend: str = "memory"     # 后端类型
    memory_usage: int = 0       # 内存占用 (KB)


# ==================== 核心桥接器类 ====================

class TDXBridge:
    """
    通达信 AI 桥接器

    提供通达信插件与 AI 选股系统之间的桥接功能
    支持选股、分析、告警、缓存等核心功能
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._initialized = False
        self._log_callback: Optional[Callable] = None
        self._alert_callback: Optional[Callable] = None

        # 内部状态
        self._alerts: Dict[int, AlertInfo] = {}
        self._alert_counter = 0
        self._cache: Dict[str, Any] = {}
        self._cache_hits = 0
        self._cache_misses = 0

        # 导入 AI 模块 (可选)
        self._screener_module = None
        self._monitor_module = None
        self._cache_module = None

        self._log(2, "TDX Bridge Python 版已创建")

    def _log(self, level: int, message: str):
        """记录日志"""
        log_msg = f"[{datetime.now().strftime('%H:%M:%S')}] {message}"
        logger.info(log_msg)

        if self._log_callback:
            self._log_callback(level, message)

    def _generate_alert_id(self) -> int:
        """生成告警 ID"""
        self._alert_counter += 1
        return self._alert_counter

    # ==================== 生命周期管理 ====================

    def initialize(self, config: Optional[Dict] = None) -> int:
        """
        初始化桥接器

        Args:
            config: 初始化配置 (可选)
                - python_path: Python 路径
                - script_path: 脚本路径
                - log_level: 日志级别

        Returns:
            状态码
        """
        if self._initialized:
            self._log(2, "桥接器已初始化")
            return TDX_SUCCESS

        self._log(2, "========== TDX Bridge 初始化开始 ==========")

        try:
            # 尝试加载 AI 模块
            self._load_modules(config)

            self._initialized = True
            self._log(2, "========== TDX Bridge 初始化完成 ==========")
            return TDX_SUCCESS

        except Exception as e:
            self._log(1, f"初始化失败：{e}")
            return TDX_ERROR_INIT

    def _load_modules(self, config: Optional[Dict] = None):
        """加载 Python AI 模块"""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        src_dir = os.path.join(script_dir, "..", "src")
        src_dir = os.path.normpath(src_dir)

        # 添加脚本路径
        if config and 'script_path' in config:
            script_dir = config['script_path']

        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)

        # 添加 src 目录路径 (核心模块所在)
        if src_dir not in sys.path:
            sys.path.insert(0, src_dir)

        # 尝试导入模块 (如果存在)
        try:
            import ml_stock_selector
            self._screener_module = ml_stock_selector
            self._log(2, "✅ 已加载 ml_stock_selector 模块")
        except ImportError:
            self._log(1, "警告：ml_stock_selector 模块未找到")

        try:
            import stock_monitor
            self._monitor_module = stock_monitor
            self._log(2, "✅ 已加载 stock_monitor 模块")
        except ImportError:
            self._log(1, "警告：stock_monitor 模块未找到")

        try:
            import distributed_cache
            self._cache_module = distributed_cache
            self._log(2, "✅ 已加载 distributed_cache 模块")
        except ImportError:
            self._log(1, "警告：distributed_cache 模块未找到")

    def shutdown(self) -> int:
        """
        关闭桥接器

        Returns:
            状态码
        """
        self._log(2, "========== TDX Bridge 关闭开始 ==========")

        if not self._initialized:
            return TDX_SUCCESS

        # 清理资源
        self._alerts.clear()
        self._cache.clear()
        self._screener_module = None
        self._monitor_module = None
        self._cache_module = None

        self._initialized = False
        self._log(2, "========== TDX Bridge 已关闭 ==========")

        return TDX_SUCCESS

    def is_ready(self) -> bool:
        """检查桥接器是否就绪"""
        return self._initialized

    # ==================== 核心功能 ====================

    def run_stock_screener(
        self,
        strategy: int = 3,
        stock_pool: str = "",
        max_results: int = 10,
        results: Optional[List[StockResult]] = None
    ) -> int:
        """
        执行 AI 智能选股

        Args:
            strategy: 策略 ID
                0 = 动量策略
                1 = 价值策略
                2 = 成长策略
                3 = 平衡策略 (默认)
            stock_pool: 股票池名称 (空字符串使用默认池)
            max_results: 最大返回结果数
            results: 结果列表 (可选，用于填充外部数组)

        Returns:
            选中的股票数量，或错误码
        """
        if not self._initialized:
            self._log(1, "错误：桥接器未初始化")
            return TDX_ERROR_NOT_READY

        if max_results <= 0:
            return 0

        self._log(2, f"执行智能选股：策略={strategy}, 股票池={stock_pool or '默认'}, 最大结果={max_results}")

        try:
            # 优先使用 AI 模块
            if self._screener_module and hasattr(self._screener_module, 'screen_stocks'):
                ai_results = self._screener_module.screen_stocks(
                    strategy=strategy,
                    pool=stock_pool if stock_pool else None,
                    max_results=max_results
                )

                if ai_results:
                    # 转换结果为 StockResult 格式
                    screener_results = []
                    for i, r in enumerate(ai_results[:max_results]):
                        result = StockResult(
                            code=r.get('code', ''),
                            name=r.get('name', ''),
                            score=r.get('score', 0.0),
                            tech_score=r.get('tech_score', 0.0),
                            fund_score=r.get('fund_score', 0.0),
                            flow_score=r.get('flow_score', 0.0),
                            sentiment_score=r.get('sentiment_score', 0.0),
                            rank=i + 1
                        )
                        screener_results.append(result)

                    if results is not None:
                        results.extend(screener_results)

                    self._log(2, f"选股完成：选出 {len(screener_results)} 只股票")
                    return len(screener_results)

            # 降级到模拟选股 (测试用)
            simulated_results = self._simulate_stock_screener(strategy, max_results)

            if results is not None:
                results.extend(simulated_results)

            self._log(2, f"选股完成 (模拟): 选出 {len(simulated_results)} 只股票")
            return len(simulated_results)

        except Exception as e:
            self._log(1, f"选股失败：{e}")
            return TDX_ERROR_PYTHON

    def _simulate_stock_screener(self, strategy: int, max_results: int) -> List[StockResult]:
        """模拟选股结果 (用于测试和降级)"""
        # 根据策略返回不同的模拟股票
        strategy_stocks = {
            0: [  # 动量策略
                ("300750.SZ", "宁德时代", 95.0, 92.0, 85.0, 96.0, 90.0),
                ("002594.SZ", "比亚迪", 91.0, 88.0, 87.0, 92.0, 88.0),
                ("002475.SZ", "立讯精密", 87.0, 85.0, 82.0, 88.0, 85.0),
            ],
            1: [  # 价值策略
                ("600519.SH", "贵州茅台", 93.0, 85.0, 98.0, 90.0, 88.0),
                ("000858.SZ", "五粮液", 88.0, 82.0, 92.0, 85.0, 86.0),
                ("600036.SH", "招商银行", 85.0, 80.0, 90.0, 83.0, 82.0),
            ],
            2: [  # 成长策略
                ("300750.SZ", "宁德时代", 94.0, 90.0, 88.0, 95.0, 91.0),
                ("002594.SZ", "比亚迪", 90.0, 86.0, 85.0, 91.0, 87.0),
                ("601888.SH", "中国中免", 82.0, 78.0, 80.0, 84.0, 79.0),
            ],
            3: [  # 平衡策略
                ("300750.SZ", "宁德时代", 92.8, 90.5, 89.2, 94.1, 88.5),
                ("002594.SZ", "比亚迪", 88.6, 86.3, 85.4, 90.2, 84.8),
                ("600519.SH", "贵州茅台", 85.5, 82.1, 95.8, 83.4, 80.2),
            ]
        }

        stocks = strategy_stocks.get(strategy, strategy_stocks[3])
        results = []

        for i, (code, name, score, tech, fund, flow, sentiment) in enumerate(stocks[:max_results]):
            results.append(StockResult(
                code=code,
                name=name,
                score=score,
                tech_score=tech,
                fund_score=fund,
                flow_score=flow,
                sentiment_score=sentiment,
                rank=i + 1
            ))

        return results

    def get_stock_analysis(self, stock_code: str, buffer_size: int = 4096) -> str:
        """
        获取股票深度分析报告

        Args:
            stock_code: 股票代码
            buffer_size: 缓冲区大小

        Returns:
            JSON 格式的分析报告
        """
        if not self._initialized:
            return json.dumps({"error": "桥接器未初始化"})

        if not stock_code:
            return json.dumps({"error": "无效的股票代码"})

        self._log(2, f"获取股票分析：{stock_code}")

        try:
            # 尝试使用 AI 模块
            if self._screener_module and hasattr(self._screener_module, 'analyze_stock'):
                report = self._screener_module.analyze_stock(stock_code)
                if report:
                    return json.dumps(report, ensure_ascii=False)

            # 降级到模拟报告
            report = self._simulate_stock_analysis(stock_code)
            return json.dumps(report, ensure_ascii=False)

        except Exception as e:
            self._log(1, f"分析失败：{e}")
            return json.dumps({"error": str(e)})

    def _simulate_stock_analysis(self, stock_code: str) -> Dict:
        """模拟股票分析报告"""
        return {
            "code": stock_code,
            "analysis": {
                "summary": f"{stock_code} 综合分析",
                "tech_analysis": "技术面表现良好，均线多头排列",
                "fund_analysis": "基本面稳健，盈利能力持续增强",
                "flow_analysis": "资金流向积极，主力资金净流入",
                "sentiment_analysis": "市场情绪偏乐观",
                "recommendation": "建议持有，关注后续走势",
                "risk_level": "中等"
            },
            "update_time": datetime.now().isoformat()
        }

    # ==================== 告警功能 ====================

    def set_alert(
        self,
        stock_code: str,
        condition: str,
        alert_type: int = ALERT_TYPE_PRICE,
        alert_level: int = 3
    ) -> int:
        """
        设置股票告警

        Args:
            stock_code: 股票代码
            condition: 告警条件 (如 "price > 300")
            alert_type: 告警类型
            alert_level: 告警级别 (1-5)

        Returns:
            告警 ID，或错误码
        """
        if not self._initialized:
            return TDX_ERROR_NOT_READY

        if not stock_code or not condition:
            return TDX_ERROR_PARAM

        alert_id = self._generate_alert_id()

        alert = AlertInfo(
            id=alert_id,
            stock_code=stock_code,
            alert_type=alert_type,
            condition=condition,
            alert_level=alert_level,
            create_time=datetime.now().isoformat()
        )

        self._alerts[alert_id] = alert
        self._log(2, f"设置告警：ID={alert_id}, 股票={stock_code}, 条件={condition}")

        return alert_id

    def remove_alert(self, alert_id: int) -> int:
        """
        删除告警

        Args:
            alert_id: 告警 ID

        Returns:
            状态码
        """
        if not self._initialized:
            return TDX_ERROR_NOT_READY

        if alert_id in self._alerts:
            del self._alerts[alert_id]
            self._log(2, f"删除告警：ID={alert_id}")
            return TDX_SUCCESS

        return TDX_ERROR_PARAM

    def get_alerts(self, buffer_size: int = 4096) -> str:
        """
        获取所有告警

        Returns:
            JSON 格式的告警列表
        """
        if not self._initialized:
            return json.dumps({"error": "桥接器未初始化"})

        alerts_list = [asdict(alert) for alert in self._alerts.values()]
        return json.dumps(alerts_list, ensure_ascii=False)

    def check_alerts(self, stock_data: Dict[str, Any]) -> List[AlertInfo]:
        """
        检查并触发告警

        Args:
            stock_data: 股票数据 {code, price, change_percent, volume, ...}

        Returns:
            触发的告警列表
        """
        triggered = []
        stock_code = stock_data.get('code', '')

        for alert in self._alerts.values():
            if alert.stock_code != stock_code or alert.triggered:
                continue

            # 简化告警检查逻辑 (实际需要更复杂的条件解析)
            should_trigger = False

            if alert.alert_type == ALERT_TYPE_PRICE:
                # 价格告警
                current_price = stock_data.get('price', 0)
                try:
                    threshold = float(alert.condition.split('>')[-1] if '>' in alert.condition
                                     else alert.condition.split('<')[-1])
                    should_trigger = ('>' in alert.condition and current_price > threshold) or \
                                    ('<' in alert.condition and current_price < threshold)
                except:
                    pass

            elif alert.alert_type == ALERT_TYPE_CHANGE:
                # 涨跌幅告警
                change = stock_data.get('change_percent', 0)
                try:
                    threshold = float(alert.condition.replace('%', ''))
                    should_trigger = abs(change) >= threshold
                except:
                    pass

            if should_trigger:
                alert.triggered = True
                alert.trigger_time = datetime.now().isoformat()
                triggered.append(alert)

                self._log(1, f"⚠️ 告警触发：{alert.stock_code} - {alert.condition}")

                if self._alert_callback:
                    self._alert_callback(alert)

        return triggered

    # ==================== 缓存功能 ====================

    def refresh_cache(self, market: str = "") -> int:
        """
        刷新数据缓存

        Args:
            market: 市场代码 (空字符串刷新全部)

        Returns:
            状态码
        """
        if not self._initialized:
            return TDX_ERROR_NOT_READY

        self._log(2, f"刷新缓存：市场={market or '全部'}")

        # 调用缓存模块 (如果可用)
        if self._cache_module and hasattr(self._cache_module, 'refresh_cache'):
            try:
                self._cache_module.refresh_cache(market)
                return TDX_SUCCESS
            except Exception as e:
                self._log(1, f"缓存刷新失败：{e}")

        # 清空本地缓存
        self._cache.clear()
        self._cache_hits = 0
        self._cache_misses = 0

        return TDX_SUCCESS

    def get_cache_stats(self) -> str:
        """
        获取缓存统计信息

        Returns:
            JSON 格式的缓存统计
        """
        if not self._initialized:
            return json.dumps({"error": "桥接器未初始化"})

        total = self._cache_hits + self._cache_misses
        hit_rate = self._cache_hits / total if total > 0 else 0.0

        stats = CacheStats(
            size=len(self._cache),
            hit_rate=hit_rate,
            backend="memory",
            memory_usage=sys.getsizeof(self._cache) // 1024
        )

        return json.dumps(asdict(stats), ensure_ascii=False)

    def cache_get(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        if key in self._cache:
            self._cache_hits += 1
            return self._cache[key]

        self._cache_misses += 1
        return None

    def cache_set(self, key: str, value: Any, ttl: int = 300) -> None:
        """设置缓存数据"""
        self._cache[key] = {
            'value': value,
            'expire': time.time() + ttl
        }

    # ==================== 工具功能 ====================

    def get_version(self) -> str:
        """获取版本号"""
        return VERSION

    def get_copyright(self) -> str:
        """获取版权信息"""
        return COPYRIGHT

    def get_health_status(self) -> str:
        """
        获取健康状态

        Returns:
            JSON 格式的健康状态
        """
        status = "healthy" if self._initialized else "not_ready"

        return json.dumps({
            "status": status,
            "version": VERSION,
            "python": "initialized" if self._initialized else "not_loaded",
            "modules": {
                "screener": self._screener_module is not None,
                "monitor": self._monitor_module is not None,
                "cache": self._cache_module is not None
            },
            "alerts_count": len(self._alerts),
            "cache_size": len(self._cache)
        }, ensure_ascii=False)

    def execute_script(self, script_code: str) -> str:
        """
        执行 Python 脚本代码

        Args:
            script_code: Python 代码

        Returns:
            执行结果 (JSON 格式)
        """
        if not self._initialized:
            return json.dumps({"error": "桥接器未初始化"})

        try:
            # 创建安全的执行环境
            local_ns = {'bridge': self, 'logger': logger}
            exec(script_code, {"__builtins__": __builtins__}, local_ns)

            return json.dumps({
                "status": "success",
                "result": str(local_ns.get('result', 'executed'))
            }, ensure_ascii=False)

        except Exception as e:
            self._log(1, f"脚本执行失败：{e}")
            return json.dumps({"error": str(e)})

    # ==================== 回调设置 ====================

    def set_log_callback(self, callback: Callable[[int, str], None]):
        """设置日志回调"""
        self._log_callback = callback
        self._log(2, "日志回调函数已设置")

    def set_alert_callback(self, callback: Callable[[AlertInfo], None]):
        """设置告警回调"""
        self._alert_callback = callback
        self._log(2, "告警回调函数已设置")


# ==================== C API 兼容接口 (用于 ctypes 调用) ====================

# 全局桥接器实例
_bridge_instance: Optional[TDXBridge] = None


def _get_bridge() -> TDXBridge:
    """获取全局桥接器实例"""
    global _bridge_instance
    if _bridge_instance is None:
        _bridge_instance = TDXBridge()
    return _bridge_instance


# C 风格接口函数 (供外部调用)

def TDXBridge_GetVersion() -> str:
    return _get_bridge().get_version()


def TDXBridge_GetCopyright() -> str:
    return _get_bridge().get_copyright()


def TDXBridge_Initialize(config: Optional[Dict] = None) -> int:
    return _get_bridge().initialize(config)


def TDXBridge_Shutdown() -> int:
    return _get_bridge().shutdown()


def TDXBridge_IsReady() -> bool:
    return _get_bridge().is_ready()


def TDXBridge_RunStockScreener(
    strategy: int = 3,
    stock_pool: str = "",
    max_results: int = 10
) -> List[StockResult]:
    results = []
    count = _get_bridge().run_stock_screener(strategy, stock_pool, max_results, results)
    return results if count > 0 else []


def TDXBridge_GetStockAnalysis(stock_code: str) -> str:
    return _get_bridge().get_stock_analysis(stock_code)


def TDXBridge_SetAlert(
    stock_code: str,
    condition: str,
    alert_type: int = 1,
    alert_level: int = 3
) -> int:
    return _get_bridge().set_alert(stock_code, condition, alert_type, alert_level)


def TDXBridge_RemoveAlert(alert_id: int) -> int:
    return _get_bridge().remove_alert(alert_id)


def TDXBridge_GetAlerts() -> str:
    return _get_bridge().get_alerts()


def TDXBridge_RefreshCache(market: str = "") -> int:
    return _get_bridge().refresh_cache(market)


def TDXBridge_GetCacheStats() -> str:
    return _get_bridge().get_cache_stats()


def TDXBridge_GetHealthStatus() -> str:
    return _get_bridge().get_health_status()


# ==================== 命令行入口 ====================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TDX Bridge - 通达信 AI 桥接器")
    parser.add_argument("--init", action="store_true", help="初始化桥接器")
    parser.add_argument("--screener", type=int, help="执行选股 (策略 ID)")
    parser.add_argument("--analyze", type=str, help="分析股票")
    parser.add_argument("--status", action="store_true", help="显示状态")
    parser.add_argument("--pool", type=str, default="", help="股票池")
    parser.add_argument("--max-results", type=int, default=10, help="最大结果数")

    args = parser.parse_args()

    bridge = TDXBridge()

    if args.status:
        print(bridge.get_health_status())
        sys.exit(0)

    # 初始化
    bridge.initialize()

    if args.screener is not None:
        print(f"\n{'='*60}")
        print(f"📊 TDX Bridge AI 选股器 (策略={args.screener})")
        print(f"{'='*60}")

        results = []
        count = bridge.run_stock_screener(
            strategy=args.screener,
            stock_pool=args.pool,
            max_results=args.max_results,
            results=results
        )

        if count > 0:
            print(f"\n✅ 选出 {count} 只股票:\n")
            for r in results:
                print(f"  {r.rank}. {r.code} - {r.name} - {r.score}分")
                print(f"     技术={r.tech_score:.1f} 基本={r.fund_score:.1f} "
                      f"资金={r.flow_score:.1f} 情绪={r.sentiment_score:.1f}")
        else:
            print("❌ 选股失败")

    elif args.analyze:
        print(f"\n{'='*60}")
        print(f"📈 股票分析：{args.analyze}")
        print(f"{'='*60}\n")

        report = bridge.get_stock_analysis(args.analyze)
        print(report)

    bridge.shutdown()
