"""
条件选股模块
支持多种技术指标和条件组合的股票筛选
"""

import logging
from typing import Dict, List, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class ConditionType(Enum):
    """条件类型"""
    GREATER = ">"  # 大于
    LESS = "<"  # 小于
    EQUAL = "="  # 等于
    GREATER_EQUAL = ">="  # 大于等于
    LESS_EQUAL = "<="  # 小于等于
    CROSS_ABOVE = "cross_above"  # 上穿
    CROSS_BELOW = "cross_below"  # 下穿
    CONTINUOUS_INCREASE = "continuous_increase"  # 连续上涨
    CONTINUOUS_DECREASE = "continuous_decrease"  # 连续下跌
    BETWEEN = "between"  # 在...之间


class IndicatorType(Enum):
    """指标类型"""
    PRICE = "price"  # 价格
    VOLUME = "volume"  # 成交量
    AMOUNT = "amount"  # 成交额
    CHANGE = "change"  # 涨跌幅
    TURNOVER = "turnover"  # 换手率
    AMPLITUDE = "amplitude"  # 振幅
    MA = "ma"  # 均线
    EMA = "ema"  # 指数均线
    MACD = "macd"  # MACD
    KDJ = "kdj"  # KDJ
    RSI = "rsi"  # RSI
    BOLL = "boll"  # 布林带
    OBV = "obv"  # OBV
    PE = "pe"  # 市盈率
    PB = "pb"  # 市净率


@dataclass
class StockCondition:
    """选股条件"""
    indicator: IndicatorType  # 指标类型
    condition: ConditionType  # 条件类型
    value: Union[float, int, List[float]]  # 比较值
    period: int = 1  # 周期 (用于技术指标)
    extra_params: Dict = field(default_factory=dict)  # 额外参数

    def __str__(self):
        return f"{self.indicator.value} {self.condition.value} {self.value}"


@dataclass
class StockResult:
    """选股结果"""
    stock_code: str  # 股票代码
    stock_name: str  # 股票名称
    match_time: str  # 匹配时间
    current_price: float  # 当前价格
    change_percent: float  # 涨跌幅
    volume: float  # 成交量
    amount: float  # 成交额
    matched_conditions: List[str]  # 匹配的条件
    score: float = 0.0  # 评分 (0-100)


class TechnicalIndicators:
    """技术指标计算器"""

    @staticmethod
    def ma(close: pd.Series, period: int = 5) -> pd.Series:
        """计算均线"""
        return close.rolling(window=period).mean()

    @staticmethod
    def ema(close: pd.Series, period: int = 12) -> pd.Series:
        """计算指数均线"""
        return close.ewm(span=period, adjust=False).mean()

    @staticmethod
    def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """计算 MACD"""
        ema_fast = close.ewm(span=fast, adjust=False).mean()
        ema_slow = close.ewm(span=slow, adjust=False).mean()
        dif = ema_fast - ema_slow
        dea = dif.ewm(span=signal, adjust=False).mean()
        macd_bar = (dif - dea) * 2
        return {
            "dif": dif,
            "dea": dea,
            "macd": macd_bar
        }

    @staticmethod
    def kdj(high: pd.Series, low: pd.Series, close: pd.Series,
            n: int = 9, m1: int = 3, m2: int = 3) -> Dict[str, pd.Series]:
        """计算 KDJ"""
        lowest_low = low.rolling(window=n).min()
        highest_high = high.rolling(window=n).max()
        rsv = (close - lowest_low) / (highest_high - lowest_low) * 100

        k = rsv.ewm(span=m1, adjust=False).mean()
        d = k.ewm(span=m2, adjust=False).mean()
        j = 3 * k - 2 * d

        return {
            "k": k,
            "d": d,
            "j": j
        }

    @staticmethod
    def rsi(close: pd.Series, period: int = 14) -> pd.Series:
        """计算 RSI"""
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    @staticmethod
    def boll(close: pd.Series, period: int = 20, std_dev: float = 2.0) -> Dict[str, pd.Series]:
        """计算布林带"""
        middle = close.rolling(window=period).mean()
        std = close.rolling(window=period).std()
        upper = middle + std_dev * std
        lower = middle - std_dev * std

        return {
            "upper": upper,
            "middle": middle,
            "lower": lower
        }

    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """计算 OBV 能量潮"""
        direction = np.sign(close.diff())
        obv = (volume * direction).cumsum()
        return obv


class StockScreener:
    """条件选股器"""

    def __init__(self, data_provider=None):
        """
        初始化选股器

        Args:
            data_provider: 数据提供者，需要有获取 K 线和实时行情的方法
        """
        self.data_provider = data_provider
        self.conditions: List[StockCondition] = []
        self.stock_pool: List[str] = []  # 股票池
        self.results: List[StockResult] = []

    def set_stock_pool(self, stocks: List[str]):
        """设置股票池"""
        self.stock_pool = stocks
        logger.info(f"股票池已设置：{len(stocks)}只股票")

    def add_condition(self, condition: StockCondition):
        """添加选股条件"""
        self.conditions.append(condition)
        logger.info(f"添加选股条件：{condition}")

    def clear_conditions(self):
        """清空所有条件"""
        self.conditions.clear()
        logger.info("选股条件已清空")

    def _check_single_condition(self, df: pd.DataFrame, condition: StockCondition) -> bool:
        """检查单个条件是否满足"""
        if df.empty or len(df) < condition.period:
            return False

        try:
            # 获取指标值
            indicator_value = self._get_indicator_value(df, condition)

            # 根据条件类型判断
            if condition.condition == ConditionType.GREATER:
                return indicator_value > condition.value
            elif condition.condition == ConditionType.LESS:
                return indicator_value < condition.value
            elif condition.condition == ConditionType.EQUAL:
                return abs(indicator_value - condition.value) < 0.001
            elif condition.condition == ConditionType.GREATER_EQUAL:
                return indicator_value >= condition.value
            elif condition.condition == ConditionType.LESS_EQUAL:
                return indicator_value <= condition.value
            elif condition.condition == ConditionType.CROSS_ABOVE:
                return self._check_cross_above(df, condition)
            elif condition.condition == ConditionType.CROSS_BELOW:
                return self._check_cross_below(df, condition)
            elif condition.condition == ConditionType.CONTINUOUS_INCREASE:
                return self._check_continuous_increase(df, condition)
            elif condition.condition == ConditionType.CONTINUOUS_DECREASE:
                return self._check_continuous_decrease(df, condition)
            elif condition.condition == ConditionType.BETWEEN:
                if isinstance(condition.value, list) and len(condition.value) == 2:
                    return condition.value[0] <= indicator_value <= condition.value[1]

            return False
        except Exception as e:
            logger.error(f"检查条件失败：{condition}, 错误：{e}")
            return False

    def _get_indicator_value(self, df: pd.DataFrame, condition: StockCondition) -> float:
        """获取指标值"""
        if condition.indicator == IndicatorType.PRICE:
            return df['Close'].iloc[-1]
        elif condition.indicator == IndicatorType.VOLUME:
            return df['Volume'].iloc[-1]
        elif condition.indicator == IndicatorType.CHANGE:
            return df['Change'].iloc[-1]
        elif condition.indicator == IndicatorType.TURNOVER:
            return df['Turnover'].iloc[-1]
        elif condition.indicator == IndicatorType.AMPLITUDE:
            return df['Amplitude'].iloc[-1]
        elif condition.indicator == IndicatorType.MA:
            return TechnicalIndicators.ma(df['Close'], condition.period).iloc[-1]
        elif condition.indicator == IndicatorType.EMA:
            return TechnicalIndicators.ema(df['Close'], condition.period).iloc[-1]
        elif condition.indicator == IndicatorType.MACD:
            macd_data = TechnicalIndicators.macd(df['Close'])
            return macd_data['dif'].iloc[-1]
        elif condition.indicator == IndicatorType.KDJ:
            kdj_data = TechnicalIndicators.kdj(df['High'], df['Low'], df['Close'])
            param = condition.extra_params.get('kdj_line', 'k')
            return kdj_data[param].iloc[-1]
        elif condition.indicator == IndicatorType.RSI:
            return TechnicalIndicators.rsi(df['Close'], condition.period).iloc[-1]
        elif condition.indicator == IndicatorType.BOLL:
            boll_data = TechnicalIndicators.boll(df['Close'], condition.period)
            param = condition.extra_params.get('boll_line', 'upper')
            return boll_data[param].iloc[-1]
        else:
            raise ValueError(f"不支持的指标类型：{condition.indicator}")

    def _check_cross_above(self, df: pd.DataFrame, condition: StockCondition) -> bool:
        """检查是否上穿"""
        if len(df) < 2:
            return False

        current = self._get_indicator_value(df, condition)
        prev_df = df.iloc[:-1]
        previous = self._get_indicator_value(prev_df, condition)

        return previous <= condition.value < current

    def _check_cross_below(self, df: pd.DataFrame, condition: StockCondition) -> bool:
        """检查是否下穿"""
        if len(df) < 2:
            return False

        current = self._get_indicator_value(df, condition)
        prev_df = df.iloc[:-1]
        previous = self._get_indicator_value(prev_df, condition)

        return previous >= condition.value > current

    def _check_continuous_increase(self, df: pd.DataFrame, condition: StockCondition) -> bool:
        """检查连续上涨"""
        days = int(condition.value)
        if len(df) < days:
            return False

        recent = df.tail(days)
        closes = recent['Close'].values

        for i in range(1, len(closes)):
            if closes[i] <= closes[i-1]:
                return False

        return True

    def _check_continuous_decrease(self, df: pd.DataFrame, condition: StockCondition) -> bool:
        """检查连续下跌"""
        days = int(condition.value)
        if len(df) < days:
            return False

        recent = df.tail(days)
        closes = recent['Close'].values

        for i in range(1, len(closes)):
            if closes[i] >= closes[i-1]:
                return False

        return True

    def _calculate_score(self, df: pd.DataFrame, matched_conditions: List[str]) -> float:
        """计算股票评分 (0-100)"""
        score = 0.0
        max_score = 100.0

        # 基础分：匹配条件数量
        condition_score = min(len(matched_conditions) * 10, 50)
        score += condition_score

        # 涨跌幅加分
        if 'Change' in df.columns:
            change = df['Change'].iloc[-1]
            if change > 0:
                score += min(change * 5, 30)
            elif change < -5:
                score -= 10

        # 成交量加分
        if 'Volume' in df.columns and 'Volume_5MA' in df.columns:
            vol_ratio = df['Volume'].iloc[-1] / df['Volume_5MA'].iloc[-1]
            if vol_ratio > 2:
                score += 20
            elif vol_ratio > 1.5:
                score += 10

        return min(max(score, 0), max_score)

    async def screen_async(self) -> List[StockResult]:
        """异步执行选股"""
        if not self.stock_pool:
            logger.warning("股票池为空")
            return []

        if not self.conditions:
            logger.warning("选股条件为空")
            return []

        results = []

        for stock_code in self.stock_pool:
            try:
                # 获取 K 线数据
                df = await self._fetch_stock_data(stock_code)
                if df is None or df.empty:
                    continue

                # 检查是否满足所有条件
                matched = []
                for condition in self.conditions:
                    if self._check_single_condition(df, condition):
                        matched.append(str(condition))

                if matched:
                    # 创建选股结果
                    result = StockResult(
                        stock_code=stock_code,
                        stock_name="",  # TODO: 从股票信息获取
                        match_time=pd.Timestamp.now().isoformat(),
                        current_price=df['Close'].iloc[-1],
                        change_percent=df.get('Change', pd.Series([0])).iloc[-1],
                        volume=df.get('Volume', pd.Series([0])).iloc[-1],
                        amount=df.get('Amount', pd.Series([0])).iloc[-1],
                        matched_conditions=matched,
                        score=self._calculate_score(df, matched)
                    )
                    results.append(result)

            except Exception as e:
                logger.error(f"筛选股票 {stock_code} 失败：{e}")
                continue

        # 按评分排序
        results.sort(key=lambda x: x.score, reverse=True)
        self.results = results

        logger.info(f"选股完成：{len(results)}只股票满足条件")
        return results

    def screen(self) -> List[StockResult]:
        """同步执行选股"""
        if not self.stock_pool or not self.conditions:
            return []

        results = []

        for stock_code in self.stock_pool:
            try:
                df = self._fetch_stock_data_sync(stock_code)
                if df is None or df.empty:
                    continue

                matched = []
                for condition in self.conditions:
                    if self._check_single_condition(df, condition):
                        matched.append(str(condition))

                if matched:
                    result = StockResult(
                        stock_code=stock_code,
                        stock_name="",
                        match_time=pd.Timestamp.now().isoformat(),
                        current_price=df['Close'].iloc[-1],
                        change_percent=df.get('Change', pd.Series([0])).iloc[-1],
                        volume=df.get('Volume', pd.Series([0])).iloc[-1],
                        amount=df.get('Amount', pd.Series([0])).iloc[-1],
                        matched_conditions=matched,
                        score=self._calculate_score(df, matched)
                    )
                    results.append(result)

            except Exception as e:
                logger.error(f"筛选股票 {stock_code} 失败：{e}")
                continue

        results.sort(key=lambda x: x.score, reverse=True)
        self.results = results

        logger.info(f"选股完成：{len(results)}只股票满足条件")
        return results

    def _fetch_stock_data_sync(self, stock_code: str) -> Optional[pd.DataFrame]:
        """同步获取股票数据"""
        if self.data_provider is None:
            return None

        try:
            # 调用数据提供者获取 K 线数据
            kline_data = self.data_provider.get_market_data(
                stock_list=[stock_code],
                period="1d",
                count=60
            )

            if not kline_data:
                return None

            # 转换为 DataFrame
            df = pd.DataFrame(kline_data.get(stock_code, []))
            return df

        except Exception as e:
            logger.error(f"获取股票数据失败：{e}")
            return None

    async def _fetch_stock_data(self, stock_code: str) -> Optional[pd.DataFrame]:
        """异步获取股票数据"""
        # TODO: 实现异步数据获取
        return self._fetch_stock_data_sync(stock_code)


# ============== 预定义选股策略 ==============

class PredefinedStrategies:
    """预定义选股策略"""

    @staticmethod
    def golden_cross() -> List[StockCondition]:
        """金叉策略：5 日均线上穿 20 日均线"""
        return [
            StockCondition(
                indicator=IndicatorType.MA,
                condition=ConditionType.CROSS_ABOVE,
                value=0,  # 值会在选股器中处理
                period=5,
                extra_params={"cross_ma": 20}
            )
        ]

    @staticmethod
    def low_kdj() -> List[StockCondition]:
        """KDJ 低位策略：K 值<20，超卖区域"""
        return [
            StockCondition(
                indicator=IndicatorType.KDJ,
                condition=ConditionType.LESS,
                value=20,
                period=1,
                extra_params={"kdj_line": "k"}
            )
        ]

    @staticmethod
    def high_rsi() -> List[StockCondition]:
        """RSI 强势策略：RSI>70，超买区域"""
        return [
            StockCondition(
                indicator=IndicatorType.RSI,
                condition=ConditionType.GREATER,
                value=70,
                period=14
            )
        ]

    @staticmethod
    def volume_surge(multiple: float = 2.0) -> List[StockCondition]:
        """放量策略：成交量是 5 日均量的多倍"""
        return [
            StockCondition(
                indicator=IndicatorType.VOLUME,
                condition=ConditionType.GREATER_EQUAL,
                value=multiple,
                period=1,
                extra_params={"volume_ratio": "5MA"}
            )
        ]

    @staticmethod
    def continuous_increase(days: int = 3) -> List[StockCondition]:
        """连续上涨策略"""
        return [
            StockCondition(
                indicator=IndicatorType.PRICE,
                condition=ConditionType.CONTINUOUS_INCREASE,
                value=days,
                period=1
            )
        ]

    @staticmethod
    def boll_breakout() -> List[StockCondition]:
        """布林带突破策略：股价上穿布林上轨"""
        return [
            StockCondition(
                indicator=IndicatorType.BOLL,
                condition=ConditionType.CROSS_ABOVE,
                value=0,
                period=20,
                extra_params={"boll_line": "upper"}
            )
        ]


# ============== 导出常用函数 ==============

def create_screener(data_provider=None, strategy: str = None) -> StockScreener:
    """创建选股器"""
    screener = StockScreener(data_provider)

    if strategy:
        if strategy == "golden_cross":
            conditions = PredefinedStrategies.golden_cross()
        elif strategy == "low_kdj":
            conditions = PredefinedStrategies.low_kdj()
        elif strategy == "high_rsi":
            conditions = PredefinedStrategies.high_rsi()
        elif strategy == "volume_surge":
            conditions = PredefinedStrategies.volume_surge()
        elif strategy == "continuous_increase":
            conditions = PredefinedStrategies.continuous_increase()
        elif strategy == "boll_breakout":
            conditions = PredefinedStrategies.boll_breakout()
        else:
            logger.warning(f"未知策略：{strategy}")
            conditions = []

        for condition in conditions:
            screener.add_condition(condition)

    return screener
