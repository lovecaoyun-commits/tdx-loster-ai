"""
实时预警系统模块
监控价格突破、指标信号并发送预警通知
"""

import logging
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class AlertType(Enum):
    """预警类型"""
    PRICE_BREAKTHROUGH = "价格突破"
    PRICE_DROPOUT = "价格跌破"
    VOLUME_SURGE = "放量预警"
    GOLDEN_CROSS = "金叉"
    DEATH_CROSS = "死叉"
    RSI_OVERSOLD = "RSI 超卖"
    RSI_OVERBOUGHT = "RSI 超买"
    KDJ_GOLDEN_CROSS = "KDJ 金叉"
    KDJ_DEATH_CROSS = "KDJ 死叉"
    BOLL_BREAKOUT = "布林带突破"
    MACD_CROSS = "MACD 交叉"
    CUSTOM = "自定义"


class AlertLevel(Enum):
    """预警等级"""
    LOW = "低"
    MEDIUM = "中"
    HIGH = "高"
    CRITICAL = "严重"


@dataclass
class AlertMessage:
    """预警消息"""
    alert_type: AlertType
    level: AlertLevel
    stock_code: str
    stock_name: str
    message: str
    current_price: float
    change_percent: float
    timestamp: datetime = field(default_factory=datetime.now)
    indicators: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            'alert_type': self.alert_type.value,
            'level': self.level.value,
            'stock_code': self.stock_code,
            'stock_name': self.stock_name,
            'message': self.message,
            'current_price': self.current_price,
            'change_percent': self.change_percent,
            'timestamp': self.timestamp.isoformat(),
            'indicators': self.indicators
        }

    def __str__(self) -> str:
        return (f"[{self.level.value}] {self.stock_code} - {self.alert_type.value}: "
                f"{self.message} (现价：{self.current_price}, 涨跌：{self.change_percent}%)")


@dataclass
class AlertCondition:
    """预警条件"""
    name: str
    alert_type: AlertType
    condition_func: Callable[[pd.DataFrame], bool]
    level: AlertLevel = AlertLevel.MEDIUM
    cooldown_seconds: int = 300  # 冷却时间（秒）
    enabled: bool = True
    last_triggered: Optional[datetime] = None

    def can_trigger(self) -> bool:
        """检查是否可以触发（冷却时间）"""
        if not self.enabled:
            return False
        if self.last_triggered is None:
            return True
        elapsed = (datetime.now() - self.last_triggered).total_seconds()
        return elapsed >= self.cooldown_seconds


class StockMonitor:
    """
    股票监控器 - 实时监控股票价格和指标
    """

    def __init__(self):
        self.alert_conditions: List[AlertCondition] = []
        self.alert_callbacks: List[Callable[[AlertMessage], None]] = []
        self.monitored_stocks: Dict[str, Dict] = {}
        self._alert_history: List[AlertMessage] = []

    def add_alert_condition(self, condition: AlertCondition):
        """添加预警条件"""
        self.alert_conditions.append(condition)
        logger.info(f"添加预警条件：{condition.name}")

    def remove_alert_condition(self, name: str):
        """移除预警条件"""
        self.alert_conditions = [c for c in self.alert_conditions if c.name != name]
        logger.info(f"移除预警条件：{name}")

    def add_alert_callback(self, callback: Callable[[AlertMessage], None]):
        """添加预警回调函数"""
        self.alert_callbacks.append(callback)
        logger.info("添加预警回调")

    def add_stock(self, stock_code: str, stock_name: str = "",
                  refresh_interval: int = 5):
        """
        添加监控股票

        Args:
            stock_code: 股票代码
            stock_name: 股票名称
            refresh_interval: 数据刷新间隔（秒）
        """
        self.monitored_stocks[stock_code] = {
            'name': stock_name,
            'refresh_interval': refresh_interval,
            'last_update': None,
            'data': None
        }
        logger.info(f"添加监控股票：{stock_code}")

    def remove_stock(self, stock_code: str):
        """移除监控股票"""
        if stock_code in self.monitored_stocks:
            del self.monitored_stocks[stock_code]
            logger.info(f"移除监控股票：{stock_code}")

    def update_stock_data(self, stock_code: str, data: pd.DataFrame):
        """更新股票数据"""
        if stock_code not in self.monitored_stocks:
            logger.warning(f"股票 {stock_code} 不在监控列表中")
            return

        self.monitored_stocks[stock_code]['data'] = data
        self.monitored_stocks[stock_code]['last_update'] = datetime.now()

    def check_alerts(self, stock_code: str, df: pd.DataFrame) -> List[AlertMessage]:
        """
        检查预警条件

        Args:
            stock_code: 股票代码
            df: 股票数据

        Returns:
            触发的预警消息列表
        """
        if df is None or df.empty:
            return []

        triggered_alerts = []
        stock_info = self.monitored_stocks.get(stock_code, {})
        stock_name = stock_info.get('name', stock_code)

        for condition in self.alert_conditions:
            if not condition.can_trigger():
                continue

            try:
                if condition.condition_func(df):
                    # 触发预警
                    current_price = df['close'].iloc[-1]
                    change = (df['close'].iloc[-1] / df['close'].iloc[-2] - 1) * 100 if len(df) > 1 else 0

                    message = AlertMessage(
                        alert_type=condition.alert_type,
                        level=condition.level,
                        stock_code=stock_code,
                        stock_name=stock_name,
                        message=condition.name,
                        current_price=round(current_price, 2),
                        change_percent=round(change, 2),
                        timestamp=datetime.now(),
                        indicators=self._calc_indicators(df)
                    )

                    triggered_alerts.append(message)
                    condition.last_triggered = datetime.now()
                    self._alert_history.append(message)

                    # 通知回调
                    for callback in self.alert_callbacks:
                        try:
                            callback(message)
                        except Exception as e:
                            logger.error(f"预警回调失败：{e}")

            except Exception as e:
                logger.debug(f"检查条件 {condition.name} 失败：{e}")

        return triggered_alerts

    def _calc_indicators(self, df: pd.DataFrame) -> Dict[str, float]:
        """计算关键指标"""
        indicators = {}

        # MA
        for p in [5, 10, 20]:
            if len(df) >= p:
                indicators[f'MA{p}'] = round(df['close'].rolling(p).mean().iloc[-1], 2)

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(6).mean().iloc[-1]
        loss = (-delta.where(delta < 0, 0)).rolling(6).mean().iloc[-1]
        if loss != 0:
            indicators['RSI6'] = round(100 - 100 / (1 + gain / loss), 2)

        # KDJ
        n = 9
        if len(df) >= n:
            low_min = df['low'].rolling(n).min().iloc[-1]
            high_max = df['high'].rolling(n).max().iloc[-1]
            if high_max != low_min:
                rsv = (df['close'].iloc[-1] - low_min) / (high_max - low_min) * 100
                indicators['RSV'] = round(rsv, 2)

        indicators['CLOSE'] = round(df['close'].iloc[-1], 2)
        return indicators

    def get_alert_history(self, limit: int = 50) -> List[AlertMessage]:
        """获取预警历史"""
        return self._alert_history[-limit:]

    def clear_history(self):
        """清空预警历史"""
        self._alert_history.clear()


# ==================== 内置预警条件工厂 ====================

class AlertConditionFactory:
    """预警条件工厂"""

    @staticmethod
    def price_breakthrough(threshold: float = 0.05, level: AlertLevel = AlertLevel.HIGH) -> AlertCondition:
        """价格突破预警（上涨超过阈值）"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < 2:
                return False
            change = (df['close'].iloc[-1] - df['close'].iloc[-2]) / df['close'].iloc[-2]
            return change >= threshold

        return AlertCondition(
            name=f"价格突破 (>{threshold*100}%)",
            alert_type=AlertType.PRICE_BREAKTHROUGH,
            condition_func=condition,
            level=level,
            cooldown_seconds=60
        )

    @staticmethod
    def price_dropout(threshold: float = 0.05, level: AlertLevel = AlertLevel.HIGH) -> AlertCondition:
        """价格跌破预警（下跌超过阈值）"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < 2:
                return False
            change = (df['close'].iloc[-1] - df['close'].iloc[-2]) / df['close'].iloc[-2]
            return change <= -threshold

        return AlertCondition(
            name=f"价格跌破 (<{-threshold*100}%)",
            alert_type=AlertType.PRICE_DROPOUT,
            condition_func=condition,
            level=level,
            cooldown_seconds=60
        )

    @staticmethod
    def volume_surge(multiple: float = 2.0, level: AlertLevel = AlertLevel.MEDIUM) -> AlertCondition:
        """放量预警"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < 6:
                return False
            avg_vol = df['volume'].rolling(5).mean().iloc[-2]
            current_vol = df['volume'].iloc[-1]
            return current_vol >= avg_vol * multiple

        return AlertCondition(
            name=f"放量 (>{multiple}倍)",
            alert_type=AlertType.VOLUME_SURGE,
            condition_func=condition,
            level=level,
            cooldown_seconds=300
        )

    @staticmethod
    def golden_cross(fast: int = 5, slow: int = 20, level: AlertLevel = AlertLevel.HIGH) -> AlertCondition:
        """金叉预警"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < slow + 2:
                return False
            fast_ma = df['close'].rolling(fast).mean()
            slow_ma = df['close'].rolling(slow).mean()
            # 当前快线在慢线上方，且之前快线在慢线下方
            return (fast_ma.iloc[-1] > slow_ma.iloc[-1] and
                    fast_ma.iloc[-2] <= slow_ma.iloc[-2])

        return AlertCondition(
            name=f"金叉 (MA{fast}上穿 MA{slow})",
            alert_type=AlertType.GOLDEN_CROSS,
            condition_func=condition,
            level=level,
            cooldown_seconds=600
        )

    @staticmethod
    def death_cross(fast: int = 5, slow: int = 20, level: AlertLevel = AlertLevel.HIGH) -> AlertCondition:
        """死叉预警"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < slow + 2:
                return False
            fast_ma = df['close'].rolling(fast).mean()
            slow_ma = df['close'].rolling(slow).mean()
            return (fast_ma.iloc[-1] < slow_ma.iloc[-1] and
                    fast_ma.iloc[-2] >= slow_ma.iloc[-2])

        return AlertCondition(
            name=f"死叉 (MA{fast}下穿 MA{slow})",
            alert_type=AlertType.DEATH_CROSS,
            condition_func=condition,
            level=level,
            cooldown_seconds=600
        )

    @staticmethod
    def rsi_oversold(period: int = 6, threshold: float = 20, level: AlertLevel = AlertLevel.MEDIUM) -> AlertCondition:
        """RSI 超卖预警"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < period + 1:
                return False
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi.iloc[-1] < threshold

        return AlertCondition(
            name=f"RSI 超卖 (<{threshold})",
            alert_type=AlertType.RSI_OVERSOLD,
            condition_func=condition,
            level=level,
            cooldown_seconds=300
        )

    @staticmethod
    def rsi_overbought(period: int = 6, threshold: float = 80, level: AlertLevel = AlertLevel.MEDIUM) -> AlertCondition:
        """RSI 超买预警"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < period + 1:
                return False
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi.iloc[-1] > threshold

        return AlertCondition(
            name=f"RSI 超买 (>{threshold})",
            alert_type=AlertType.RSI_OVERBOUGHT,
            condition_func=condition,
            level=level,
            cooldown_seconds=300
        )

    @staticmethod
    def kdj_golden_cross(n: int = 9, level: AlertLevel = AlertLevel.HIGH) -> AlertCondition:
        """KDJ 金叉预警"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < n + 2:
                return False
            low_min = df['low'].rolling(n).min()
            high_max = df['high'].rolling(n).max()
            rsv = (df['close'] - low_min) / (high_max - low_min) * 100
            k = rsv.ewm(span=3, adjust=False).mean()
            d = k.ewm(span=3, adjust=False).mean()
            return (k.iloc[-1] > d.iloc[-1] and k.iloc[-2] <= d.iloc[-2])

        return AlertCondition(
            name="KDJ 金叉",
            alert_type=AlertType.KDJ_GOLDEN_CROSS,
            condition_func=condition,
            level=level,
            cooldown_seconds=600
        )

    @staticmethod
    def kdj_death_cross(n: int = 9, level: AlertLevel = AlertLevel.HIGH) -> AlertCondition:
        """KDJ 死叉预警"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < n + 2:
                return False
            low_min = df['low'].rolling(n).min()
            high_max = df['high'].rolling(n).max()
            rsv = (df['close'] - low_min) / (high_max - low_min) * 100
            k = rsv.ewm(span=3, adjust=False).mean()
            d = k.ewm(span=3, adjust=False).mean()
            return (k.iloc[-1] < d.iloc[-1] and k.iloc[-2] >= d.iloc[-2])

        return AlertCondition(
            name="KDJ 死叉",
            alert_type=AlertType.KDJ_DEATH_CROSS,
            condition_func=condition,
            level=level,
            cooldown_seconds=600
        )

    @staticmethod
    def boll_breakout(period: int = 20, std_dev: float = 2, level: AlertLevel = AlertLevel.HIGH) -> AlertCondition:
        """布林带突破预警"""
        def condition(df: pd.DataFrame) -> bool:
            if len(df) < period + 2:
                return False
            middle = df['close'].rolling(period).mean()
            std = df['close'].rolling(period).std()
            upper = middle + std_dev * std
            # 收盘价上穿布林带上轨
            return (df['close'].iloc[-1] > upper.iloc[-1] and
                    df['close'].iloc[-2] <= upper.iloc[-2])

        return AlertCondition(
            name="布林带突破",
            alert_type=AlertType.BOLL_BREAKOUT,
            condition_func=condition,
            level=level,
            cooldown_seconds=600
        )


# ==================== 便捷函数 ====================

def create_default_monitor() -> StockMonitor:
    """创建默认监控器（包含常用预警条件）"""
    monitor = StockMonitor()

    # 添加常用预警条件
    monitor.add_alert_condition(AlertConditionFactory.price_breakthrough())
    monitor.add_alert_condition(AlertConditionFactory.price_dropout())
    monitor.add_alert_condition(AlertConditionFactory.volume_surge())
    monitor.add_alert_condition(AlertConditionFactory.golden_cross())
    monitor.add_alert_condition(AlertConditionFactory.death_cross())
    monitor.add_alert_condition(AlertConditionFactory.rsi_oversold())
    monitor.add_alert_condition(AlertConditionFactory.rsi_overbought())
    monitor.add_alert_condition(AlertConditionFactory.kdj_golden_cross())
    monitor.add_alert_condition(AlertConditionFactory.kdj_death_cross())
    monitor.add_alert_condition(AlertConditionFactory.boll_breakout())

    return monitor


def qq_notify_callback(alert: AlertMessage):
    """QQ 通知回调（示例）"""
    # 这里可以集成 QQ 推送接口
    print(f"\n{'='*50}")
    print(f"🔔 QQ 预警通知")
    print(f"{'='*50}")
    print(f"股票：{alert.stock_code} - {alert.stock_name}")
    print(f"类型：{alert.alert_type.value}")
    print(f"等级：{alert.level.value}")
    print(f"消息：{alert.message}")
    print(f"现价：{alert.current_price} ({alert.change_percent:+.2f}%)")
    print(f"时间：{alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}\n")


# ==================== 主程序（测试） ====================

if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parent))

    from tdx_data_access import get_sample_data

    logging.basicConfig(level=logging.INFO)

    print("=== 实时预警系统测试 ===\n")

    # 获取示例数据
    df = get_sample_data()
    print(f"✓ 示例数据加载完成，共 {len(df)} 行")

    # 创建监控器
    monitor = create_default_monitor()
    print(f"✓ 已创建默认监控器，包含 {len(monitor.alert_conditions)} 个预警条件")

    # 添加股票
    monitor.add_stock('000001.SZ', '平安银行')
    monitor.add_alert_callback(qq_notify_callback)

    # 模拟实时检查
    print("\n模拟实时检查...")
    test_data = df.tail(30).copy()  # 取最近 30 条数据

    # 检查预警
    alerts = monitor.check_alerts('000001.SZ', test_data)

    if alerts:
        print(f"\n触发 {len(alerts)} 个预警:")
        for alert in alerts:
            print(f"\n  {alert}")
            print(f"  指标：{alert.indicators}")
    else:
        print("\n当前未触发预警条件")

    # 显示预警历史
    history = monitor.get_alert_history()
    if history:
        print(f"\n预警历史：{len(history)} 条")

    print("\n=== 测试完成 ===")
