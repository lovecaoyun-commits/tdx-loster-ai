"""
通达信 TQ 插件集成模块
将 DLL 桥接器与通达信 TQ (tqcenter) API 集成，实现双向数据同步

使用方法:
1. 将此文件复制到通达信 PYPlugins 目录
2. 在通达信中加载插件
3. 通过 TQ 接口调用 AI 选股功能
"""

import os
import sys
import logging
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

# 尝试导入通达信 TQ API
try:
    from tqcenter import tq
    TQ_AVAILABLE = True
except Exception as e:
    TQ_AVAILABLE = False
    print(f"Warning: Cannot import tqcenter: {e}")

# 添加桥接器路径
BRIDGE_PATH = Path(__file__).parent.parent / "tdx_dll_bridge" / "src"
if str(BRIDGE_PATH) not in sys.path:
    sys.path.insert(0, str(BRIDGE_PATH))

# 导入桥接器模块
try:
    import bridge_api
    BRIDGE_AVAILABLE = True
except Exception as e:
    BRIDGE_AVAILABLE = False
    print(f"Warning: Cannot import bridge_api: {e}")

logger = logging.getLogger("tdx_tq_integration")


class TQIntegration:
    """
    通达信 TQ 与 AI 桥接器集成类
    实现 TQ 数据 → AI 分析 → 结果返回 TQ 的完整流程
    """

    def __init__(self):
        self.initialized = False
        self.tq_available = TQ_AVAILABLE
        self.bridge_available = BRIDGE_AVAILABLE
        self._cache = {}

    def initialize(self, config: Dict = None) -> bool:
        """
        初始化集成模块

        Args:
            config: 配置字典

        Returns:
            初始化结果
        """
        logger.info("正在初始化 TQ 集成模块...")

        if not self.tq_available:
            logger.warning("通达信 TQ API 不可用")
        else:
            logger.info("通达信 TQ API 可用")

        if not self.bridge_available:
            logger.warning("AI 桥接器不可用")
        else:
            # 初始化桥接器
            bridge_api.initialize_bridge(config)
            logger.info("AI 桥接器已初始化")

        self.initialized = True
        logger.info("TQ 集成模块初始化完成")
        return True

    def shutdown(self):
        """关闭集成模块"""
        if self.bridge_available:
            bridge_api.shutdown_bridge()
        self.initialized = False
        logger.info("TQ 集成模块已关闭")

    # ==================== TQ 数据获取 ====================

    def get_tdx_stocks(self, block_name: str = "沪深 A 股") -> List[str]:
        """
        从通达信获取板块成分股

        Args:
            block_name: 板块名称

        Returns:
            股票代码列表
        """
        if not self.tq_available:
            logger.warning("TQ API 不可用")
            return []

        try:
            # 使用 TQ API 获取板块成分股
            # 注意：这需要通达信支持相应的 API
            stocks = tq.get_block_stocks(block_name)
            logger.info(f"获取板块 {block_name} 成分股：{len(stocks)} 只")
            return stocks
        except Exception as e:
            logger.error(f"获取板块成分股失败：{e}")
            return []

    def get_tdx_quotes(self, stock_codes: List[str]) -> Dict[str, Dict]:
        """
        从通达信获取实时行情

        Args:
            stock_codes: 股票代码列表

        Returns:
            行情数据字典
        """
        if not self.tq_available:
            return {}

        try:
            quotes = {}
            for code in stock_codes:
                try:
                    quote = tq.get_market_snapshot(stock_code=code)
                    quotes[code] = quote
                except Exception as e:
                    logger.warning(f"获取 {code} 行情失败：{e}")

            logger.info(f"获取行情：{len(quotes)} 只股票")
            return quotes
        except Exception as e:
            logger.error(f"获取行情失败：{e}")
            return {}

    def get_tdx_kline(
        self,
        stock_code: str,
        period: str = "1d",
        count: int = 100
    ) -> List[Dict]:
        """
        从通达信获取 K 线数据

        Args:
            stock_code: 股票代码
            period: K 线周期
            count: 获取数量

        Returns:
            K 线数据列表
        """
        if not self.tq_available:
            return []

        try:
            kline = tq.get_market_data(
                stock_list=[stock_code],
                period=period,
                count=count
            )
            logger.info(f"获取 {stock_code} K 线：{count} 条")
            return kline
        except Exception as e:
            logger.error(f"获取 K 线失败：{e}")
            return []

    # ==================== AI 选股集成 ====================

    def run_ai_screener(
        self,
        strategy: int = 3,
        stock_pool: str = "沪深 A 股",
        max_results: int = 50,
        use_tdx_stocks: bool = True
    ) -> List[Dict]:
        """
        运行 AI 选股器并返回 TQ 格式结果

        Args:
            strategy: 选股策略
            stock_pool: 股票池
            max_results: 最大结果数
            use_tdx_stocks: 是否使用通达信股票池

        Returns:
            AI 选股结果 (TQ 格式)
        """
        if not self.bridge_available:
            logger.error("AI 桥接器不可用")
            return []

        logger.info(f"运行 AI 选股：策略={strategy}, 股票池={stock_pool}")

        # 如果需要，先从通达信获取股票池
        stock_list = []
        if use_tdx_stocks and self.tq_available:
            stock_list = self.get_tdx_stocks(stock_pool)
            logger.info(f"从通达信获取股票池：{len(stock_list)} 只")

        # 调用 AI 选股器
        results = bridge_api.screen_stocks(
            strategy=strategy,
            stock_pool=stock_pool,
            max_results=max_results
        )

        # 转换为 TQ 格式
        tdx_results = []
        for result in results:
            tdx_result = {
                'code': result[0],
                'name': self._get_stock_name(result[0]),
                'score': result[1],
                'tech_score': result[2],
                'fund_score': result[3],
                'flow_score': result[4],
                'sentiment_score': result[5],
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            tdx_results.append(tdx_result)

        logger.info(f"AI 选股完成：选出 {len(tdx_results)} 只股票")
        return tdx_results

    def analyze_tdx_stock(self, stock_code: str) -> Dict:
        """
        分析通达信股票

        Args:
            stock_code: 股票代码

        Returns:
            分析报告
        """
        if not self.bridge_available:
            return {}

        # 先从 TQ 获取数据
        if self.tq_available:
            try:
                quote = tq.get_market_snapshot(stock_code=stock_code)
                kline = tq.get_market_data(
                    stock_list=[stock_code],
                    period="1d",
                    count=60
                )
            except Exception as e:
                logger.warning(f"获取 TQ 数据失败：{e}")
                quote = {}
                kline = []
        else:
            quote = {}
            kline = []

        # 调用 AI 分析
        report = bridge_api.analyze_stock(stock_code)

        # 合并数据
        report['tdx_quote'] = quote
        report['tdx_kline'] = kline
        report['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        return report

    # ==================== 监控告警集成 ====================

    def set_tdx_alert(
        self,
        stock_code: str,
        alert_type: int,
        condition: str,
        alert_level: int = 1,
        send_tdx_warn: bool = True
    ) -> bool:
        """
        设置监控告警并同步到通达信

        Args:
            stock_code: 股票代码
            alert_type: 告警类型
            condition: 条件
            alert_level: 告警级别
            send_tdx_warn: 是否发送到通达信预警

        Returns:
            设置结果
        """
        if not self.bridge_available:
            return False

        # 设置 AI 告警
        result = bridge_api.set_alert(
            stock_code=stock_code,
            alert_type=alert_type,
            condition=condition,
            alert_level=alert_level
        )

        # 同步到通达信
        if result and send_tdx_warn and self.tq_available:
            try:
                # 使用 TQ 的预警功能
                tq.send_warn(
                    stock_list=[stock_code],
                    price_list=[0],
                    close_list=[0],
                    volum_list=[0],
                    count=1
                )
                logger.info(f"告警已同步到通达信：{stock_code}")
            except Exception as e:
                logger.warning(f"同步告警到通达信失败：{e}")

        return result

    def check_tdx_alerts(self) -> List[Dict]:
        """
        检查通达信股票是否触发告警

        Returns:
            触发的告警列表
        """
        if not self.bridge_available:
            return []

        alerts = bridge_api.get_alerts()

        # 如果需要，获取实时行情来检查告警
        if self.tq_available and alerts:
            for alert in alerts:
                try:
                    quote = tq.get_market_snapshot(
                        stock_code=alert.get('stock_code', '')
                    )
                    alert['current_price'] = quote.get('Price', 0)
                except:
                    pass

        return alerts

    # ==================== 缓存集成 ====================

    def refresh_tdx_cache(self, market: str = "AG") -> bool:
        """
        刷新通达信数据缓存

        Args:
            market: 市场代码

        Returns:
            刷新结果
        """
        if not self.bridge_available:
            return False

        result = bridge_api.refresh_cache(market)

        if self.tq_available and result:
            try:
                # 刷新通达信缓存
                tq.refresh_cache()
                logger.info("通达信缓存已刷新")
            except Exception as e:
                logger.warning(f"刷新通达信缓存失败：{e}")

        return result

    def get_cache_info(self) -> Dict:
        """获取缓存信息"""
        info = {
            'bridge_cache': {},
            'tdx_cache': {}
        }

        if self.bridge_available:
            info['bridge_cache'] = bridge_api.get_cache_stats()

        if self.tq_available:
            # 尝试获取通达信缓存统计
            try:
                info['tdx_cache'] = {
                    'available': True,
                    'status': 'active'
                }
            except:
                info['tdx_cache'] = {
                    'available': True,
                    'status': 'unknown'
                }

        return info

    # ==================== 工具方法 ====================

    def _get_stock_name(self, stock_code: str) -> str:
        """
        获取股票名称

        Args:
            stock_code: 股票代码

        Returns:
            股票名称
        """
        if not self.tq_available:
            return stock_code

        try:
            info = tq.get_stock_info(stock_code=stock_code)
            return info.get('name', stock_code)
        except:
            return stock_code

    def get_health_status(self) -> Dict:
        """获取系统健康状态"""
        status = {
            'initialized': self.initialized,
            'tq_available': self.tq_available,
            'bridge_available': self.bridge_available,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

        if self.bridge_available:
            status['bridge_status'] = bridge_api.get_health_status()

        return status


# ==================== 全局单例 ====================

_integration: Optional[TQIntegration] = None


def get_integration() -> TQIntegration:
    """获取集成模块单例"""
    global _integration
    if _integration is None:
        _integration = TQIntegration()
    return _integration


# ==================== TQ 插件入口函数 ====================

def tq_init():
    """TQ 插件初始化函数"""
    logger.info("TQ 插件初始化...")
    integration = get_integration()
    integration.initialize()
    return integration.initialized


def tq_exit():
    """TQ 插件退出函数"""
    logger.info("TQ 插件退出...")
    integration = get_integration()
    integration.shutdown()


def tq_run_screener(strategy: int = 3, max_results: int = 50) -> str:
    """
    TQ 插件选股函数

    Args:
        strategy: 策略类型
        max_results: 最大结果数

    Returns:
        JSON 格式结果
    """
    integration = get_integration()
    results = integration.run_ai_screener(
        strategy=strategy,
        max_results=max_results
    )
    return json.dumps(results, ensure_ascii=False)


def tq_analyze_stock(stock_code: str) -> str:
    """
    TQ 插件股票分析函数

    Args:
        stock_code: 股票代码

    Returns:
        JSON 格式分析报告
    """
    integration = get_integration()
    report = integration.analyze_tdx_stock(stock_code)
    return json.dumps(report, ensure_ascii=False)


def tq_get_status() -> str:
    """
    TQ 插件状态查询函数

    Returns:
        JSON 格式状态信息
    """
    integration = get_integration()
    status = integration.get_health_status()
    return json.dumps(status, ensure_ascii=False)


# ==================== 测试入口 ====================

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("=" * 60)
    print("通达信 TQ 集成模块测试")
    print("=" * 60)

    # 初始化
    integration = get_integration()
    integration.initialize()

    # 测试状态
    print("\n【测试】系统状态")
    status = integration.get_health_status()
    print(f"状态：{json.dumps(status, indent=2, ensure_ascii=False)}")

    # 测试选股
    print("\n【测试】AI 选股")
    results = integration.run_ai_screener(max_results=5)
    for result in results:
        print(f"  {result['code']}: 总分={result['score']:.2f}")

    print("\n测试完成!")
