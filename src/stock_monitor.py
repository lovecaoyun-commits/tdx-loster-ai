"""
实盘监控告警模块
实时监控股票价格、指标、资金流等，触发告警通知
"""

import logging
import time
import threading
from typing import Any, Callable, Dict, List, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from abc import ABC, abstractmethod
import json

logger = logging.getLogger(__name__)


class AlertType(Enum):
    """告警类型"""
    PRICE_UP = "price_up"  # 价格上涨
    PRICE_DOWN = "price_down"  # 价格下跌
    VOLUME_SPIKE = "volume_spike"  # 成交量异动
    BREAK_RESISTANCE = "break_resistance"  # 突破阻力位
    BREAK_SUPPORT = "break_support"  # 跌破支撑位
    CROSS_MA = "cross_ma"  # 穿越均线
    GOLDEN_CROSS = "golden_cross"  # 金叉
    DEATH_CROSS = "death_cross"  # 死叉
    RSI_OVERBOUGHT = "rsi_overbought"  # RSI 超买
    RSI_OVERSOLD = "rsi_oversold"  # RSI 超卖
    MACD_SIGNAL = "macd_signal"  # MACD 信号
    FLOW_IN = "flow_in"  # 资金流入
    FLOW_OUT = "flow_out"  # 资金流出
    CUSTOM = "custom"  # 自定义条件


class AlertLevel(Enum):
    """告警级别"""
    INFO = "info"  # 普通信息
    WARNING = "warning"  # 警告
    CRITICAL = "critical"  # 严重告警
    EMERGENCY = "emergency"  # 紧急告警


@dataclass
class AlertCondition:
    """告警条件"""
    stock_code: str  # 股票代码
    alert_type: AlertType  # 告警类型
    threshold: float  # 触发阈值
    level: AlertLevel = AlertLevel.WARNING  # 告警级别
    enabled: bool = True  # 是否启用
    description: str = ""  # 条件描述
    extra_params: Dict[str, Any] = field(default_factory=dict)  # 额外参数


@dataclass
class AlertMessage:
    """告警消息"""
    id: str  # 告警 ID
    stock_code: str  # 股票代码
    stock_name: str  # 股票名称
    alert_type: AlertType  # 告警类型
    level: AlertLevel  # 告警级别
    message: str  # 消息内容
    current_value: float  # 当前值
    threshold_value: float  # 阈值
    triggered_at: datetime  # 触发时间
    data: Dict[str, Any] = field(default_factory=dict)  # 附加数据


class AlertNotifier(ABC):
    """告警通知器基类"""

    @abstractmethod
    def send(self, alert: AlertMessage) -> bool:
        """发送告警"""
        pass


class ConsoleNotifier(AlertNotifier):
    """控制台通知器"""

    def send(self, alert: AlertMessage) -> bool:
        """在控制台打印告警"""
        level_emoji = {
            AlertLevel.INFO: "ℹ️",
            AlertLevel.WARNING: "⚠️",
            AlertLevel.CRITICAL: "🔴",
            AlertLevel.EMERGENCY: "🚨"
        }

        emoji = level_emoji.get(alert.level, "📢")

        print(f"\n{emoji} [{alert.level.value.upper()}] {alert.stock_code} - {alert.stock_name}")
        print(f"   类型：{alert.alert_type.value}")
        print(f"   消息：{alert.message}")
        print(f"   当前值：{alert.current_value}")
        print(f"   阈值：{alert.threshold_value}")
        print(f"   时间：{alert.triggered_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        return True


class QQNotifier(AlertNotifier):
    """QQ 通知器"""

    def __init__(self, qq_config: Optional[Dict[str, Any]] = None):
        """
        初始化 QQ 通知器

        Args:
            qq_config: QQ 配置，包括：
                - executable_path: QQ 可执行文件路径
                - recipient_qq: 接收者 QQ 号
        """
        self.config = qq_config or {}
        self._last_send_time: Dict[str, datetime] = {}
        self._cooldown_seconds = 60  # 相同股票告警冷却时间

    def send(self, alert: AlertMessage) -> bool:
        """发送 QQ 告警"""
        # 检查冷却时间
        cooldown_key = f"{alert.stock_code}:{alert.alert_type.value}"
        last_time = self._last_send_time.get(cooldown_key)

        if last_time and (datetime.now() - last_time).total_seconds() < self._cooldown_seconds:
            logger.info(f"告警冷却中，跳过：{cooldown_key}")
            return False

        # 构建告警消息
        level_emoji = {
            AlertLevel.INFO: "ℹ️",
            AlertLevel.WARNING: "⚠️",
            AlertLevel.CRITICAL: "🔴",
            AlertLevel.EMERGENCY: "🚨"
        }

        emoji = level_emoji.get(alert.level, "📢")

        message = (
            f"{emoji}【{alert.level.value.upper()}】{alert.stock_code} - {alert.stock_name}\n"
            f"类型：{alert.alert_type.value}\n"
            f"消息：{alert.message}\n"
            f"当前价：{alert.current_value}\n"
            f"阈值：{alert.threshold_value}\n"
            f"时间：{alert.triggered_at.strftime('%Y-%m-%d %H:%M:%S')}"
        )

        # TODO: 实际项目中应调用 QQ 发送接口
        # 这里使用控制台模拟
        print(f"\n[QQ 推送] {message}\n")

        # 记录发送时间
        self._last_send_time[cooldown_key] = datetime.now()

        return True


class StockMonitor:
    """股票监控器"""

    def __init__(self):
        """初始化股票监控器"""
        self._conditions: List[AlertCondition] = []
        self._notifiers: List[AlertNotifier] = []
        self._alerts_history: List[AlertMessage] = []
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._check_interval = 5  # 检查间隔（秒）
        self._stock_data_cache: Dict[str, Any] = {}

    def add_condition(self, condition: AlertCondition) -> None:
        """添加告警条件"""
        self._conditions.append(condition)
        logger.info(f"添加告警条件：{condition.stock_code} - {condition.alert_type.value}")

    def remove_condition(self, stock_code: str,
                         alert_type: Optional[AlertType] = None) -> int:
        """
        移除告警条件

        Args:
            stock_code: 股票代码
            alert_type: 告警类型（可选，不提供则移除该股票所有条件）

        Returns:
            移除的条件数量
        """
        if alert_type is None:
            removed = [c for c in self._conditions if c.stock_code == stock_code]
            self._conditions = [c for c in self._conditions if c.stock_code != stock_code]
        else:
            removed = [
                c for c in self._conditions
                if c.stock_code == stock_code and c.alert_type == alert_type
            ]
            self._conditions = [
                c for c in self._conditions
                if not (c.stock_code == stock_code and c.alert_type == alert_type)
            ]

        logger.info(f"移除 {len(removed)} 个告警条件")
        return len(removed)

    def add_notifier(self, notifier: AlertNotifier) -> None:
        """添加通知器"""
        self._notifiers.append(notifier)
        logger.info(f"添加通知器：{notifier.__class__.__name__}")

    def enable_all_conditions(self) -> None:
        """启用所有条件"""
        for condition in self._conditions:
            condition.enabled = True

    def disable_all_conditions(self) -> None:
        """禁用所有条件"""
        for condition in self._conditions:
            condition.enabled = False

    def update_stock_data(self, stock_code: str, data: Dict[str, Any]) -> None:
        """更新股票数据"""
        self._stock_data_cache[stock_code] = {
            **data,
            "updated_at": datetime.now()
        }

    def check_conditions(self, stock_code: str,
                         current_price: float,
                         volume: float = 0,
                         ma5: Optional[float] = None,
                         ma20: Optional[float] = None,
                         rsi: Optional[float] = None,
                         **kwargs) -> List[AlertMessage]:
        """
        检查告警条件

        Args:
            stock_code: 股票代码
            current_price: 当前价格
            volume: 成交量
            ma5: 5 日均线
            ma20: 20 日均线
            rsi: RSI 指标
            **kwargs: 其他数据

        Returns:
            触发的告警列表
        """
        triggered_alerts = []

        for condition in self._conditions:
            if not condition.enabled or condition.stock_code != stock_code:
                continue

            alert = self._check_single_condition(condition, current_price,
                                                  volume, ma5, ma20, rsi, **kwargs)

            if alert:
                triggered_alerts.append(alert)
                self._alerts_history.append(alert)

                # 发送通知
                for notifier in self._notifiers:
                    try:
                        notifier.send(alert)
                    except Exception as e:
                        logger.error(f"发送告警失败：{e}")

        return triggered_alerts

    def _check_single_condition(self, condition: AlertCondition,
                                 current_price: float,
                                 volume: float,
                                 ma5: Optional[float],
                                 ma20: Optional[float],
                                 rsi: Optional[float],
                                 **kwargs) -> Optional[AlertMessage]:
        """检查单个告警条件"""
        triggered = False
        current_value = current_price
        message = ""

        # 价格相关告警
        if condition.alert_type == AlertType.PRICE_UP:
            if current_price >= condition.threshold:
                triggered = True
                message = f"价格上涨至 {current_price:.2f}，突破阈值 {condition.threshold:.2f}"

        elif condition.alert_type == AlertType.PRICE_DOWN:
            if current_price <= condition.threshold:
                triggered = True
                message = f"价格下跌至 {current_price:.2f}，跌破阈值 {condition.threshold:.2f}"

        # 均线穿越
        elif condition.alert_type == AlertType.CROSS_MA:
            ma_value = kwargs.get('ma_value', ma5)
            if ma_value and current_price > ma_value > current_price * 0.99:
                triggered = True
                message = f"价格上穿 MA({condition.extra_params.get('period', 5)}): {ma_value:.2f}"

        elif condition.alert_type == AlertType.GOLDEN_CROSS:
            close_ma5 = kwargs.get('close_ma5', 0)
            prev_close_ma5 = kwargs.get('prev_close_ma5', 0)
            close_ma10 = kwargs.get('close_ma10', 0)
            prev_close_ma10 = kwargs.get('prev_close_ma10', 0)

            if prev_close_ma5 <= prev_close_ma10 and close_ma5 > close_ma10:
                triggered = True
                message = "出现金叉信号"

        elif condition.alert_type == AlertType.DEATH_CROSS:
            close_ma5 = kwargs.get('close_ma5', 0)
            prev_close_ma5 = kwargs.get('prev_close_ma5', 0)
            close_ma10 = kwargs.get('close_ma10', 0)
            prev_close_ma10 = kwargs.get('prev_close_ma10', 0)

            if prev_close_ma5 >= prev_close_ma10 and close_ma5 < close_ma10:
                triggered = True
                message = "出现死叉信号"

        # RSI 超买超卖
        elif condition.alert_type == AlertType.RSI_OVERBOUGHT:
            if rsi and rsi >= condition.threshold:
                triggered = True
                current_value = rsi
                message = f"RSI 超买：{rsi:.2f} >= {condition.threshold:.2f}"

        elif condition.alert_type == AlertType.RSI_OVERSOLD:
            if rsi and rsi <= condition.threshold:
                triggered = True
                current_value = rsi
                message = f"RSI 超卖：{rsi:.2f} <= {condition.threshold:.2f}"

        # 成交量异动
        elif condition.alert_type == AlertType.VOLUME_SPIKE:
            avg_volume = kwargs.get('avg_volume', 0)
            if avg_volume and volume >= avg_volume * condition.threshold:
                triggered = True
                current_value = volume
                message = f"成交量异动：{volume:.0f} (均量{avg_volume:.0f}的{condition.threshold}倍)"

        if triggered:
            alert = AlertMessage(
                id=f"{condition.stock_code}_{condition.alert_type.value}_{int(time.time())}",
                stock_code=condition.stock_code,
                stock_name=kwargs.get('stock_name', ''),
                alert_type=condition.alert_type,
                level=condition.level,
                message=message,
                current_value=current_value,
                threshold_value=condition.threshold,
                triggered_at=datetime.now(),
                data=kwargs
            )
            return alert

        return None

    def start_monitoring(self, interval: int = 5) -> None:
        """
        开始监控

        Args:
            interval: 检查间隔（秒）
        """
        if self._monitoring:
            logger.warning("监控已在运行中")
            return

        self._monitoring = True
        self._check_interval = interval
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        logger.info(f"开始监控，检查间隔：{interval}秒")

    def stop_monitoring(self) -> None:
        """停止监控"""
        self._monitoring = False

        if self._monitor_thread:
            self._monitor_thread.join(timeout=10)

        logger.info("停止监控")

    def _monitor_loop(self) -> None:
        """监控循环"""
        while self._monitoring:
            try:
                # 这里应该从数据源获取最新数据
                # 实际项目中应集成实时行情接口
                time.sleep(self._check_interval)
            except Exception as e:
                logger.error(f"监控循环错误：{e}")

    def get_alerts_history(self, stock_code: Optional[str] = None,
                           limit: int = 100) -> List[AlertMessage]:
        """
        获取历史告警

        Args:
            stock_code: 股票代码（可选）
            limit: 返回数量限制

        Returns:
            历史告警列表
        """
        alerts = self._alerts_history

        if stock_code:
            alerts = [a for a in alerts if a.stock_code == stock_code]

        return alerts[-limit:]

    def get_stats(self) -> Dict[str, Any]:
        """获取监控统计"""
        return {
            "monitoring": self._monitoring,
            "check_interval": self._check_interval,
            "conditions_count": len(self._conditions),
            "enabled_conditions": len([c for c in self._conditions if c.enabled]),
            "alerts_count": len(self._alerts_history),
            "notifiers_count": len(self._notifiers)
        }


# 预定义告警条件工厂
class AlertPresets:
    """预定义告警条件"""

    @staticmethod
    def price_breakout(stock_code: str, resistance: float,
                       support: float,
                       level: AlertLevel = AlertLevel.WARNING) -> List[AlertCondition]:
        """
        突破告警

        Args:
            stock_code: 股票代码
            resistance: 阻力位
            support: 支撑位
            level: 告警级别

        Returns:
            告警条件列表
        """
        return [
            AlertCondition(
                stock_code=stock_code,
                alert_type=AlertType.BREAK_RESISTANCE,
                threshold=resistance,
                level=level,
                description=f"突破阻力位 {resistance}"
            ),
            AlertCondition(
                stock_code=stock_code,
                alert_type=AlertType.BREAK_SUPPORT,
                threshold=support,
                level=level,
                description=f"跌破支撑位 {support}"
            )
        ]

    @staticmethod
    def ma_cross(stock_code: str, ma_period: int = 20,
                 level: AlertLevel = AlertLevel.WARNING) -> AlertCondition:
        """
        均线穿越告警

        Args:
            stock_code: 股票代码
            ma_period: 均线周期
            level: 告警级别

        Returns:
            告警条件
        """
        return AlertCondition(
            stock_code=stock_code,
            alert_type=AlertType.CROSS_MA,
            threshold=0,
            level=level,
            description=f"穿越 MA{ma_period}",
            extra_params={"period": ma_period}
        )

    @staticmethod
    def rsi_extreme(stock_code: str,
                    overbought: float = 70,
                    oversold: float = 30,
                    level: AlertLevel = AlertLevel.WARNING) -> List[AlertCondition]:
        """
        RSI 极值告警

        Args:
            stock_code: 股票代码
            overbought: 超买阈值
            oversold: 超卖阈值
            level: 告警级别

        Returns:
            告警条件列表
        """
        return [
            AlertCondition(
                stock_code=stock_code,
                alert_type=AlertType.RSI_OVERBOUGHT,
                threshold=overbought,
                level=level,
                description=f"RSI 超买 (>{overbought})"
            ),
            AlertCondition(
                stock_code=stock_code,
                alert_type=AlertType.RSI_OVERSOLD,
                threshold=oversold,
                level=level,
                description=f"RSI 超卖 (<{oversold})"
            )
        ]

    @staticmethod
    def volume_spike_alert(stock_code: str,
                           multiplier: float = 3.0,
                           level: AlertLevel = AlertLevel.WARNING) -> AlertCondition:
        """
        成交量异动告警

        Args:
            stock_code: 股票代码
            multiplier: 放量倍数
            level: 告警级别

        Returns:
            告警条件
        """
        return AlertCondition(
            stock_code=stock_code,
            alert_type=AlertType.VOLUME_SPIKE,
            threshold=multiplier,
            level=level,
            description=f"成交量放大{multiplier}倍"
        )
