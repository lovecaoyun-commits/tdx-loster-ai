"""
TA-Lib 技术指标计算模块
基于通达信 TDXQuant 结合 TA-Lib 库的专业技术指标实现
支持所有常用技术指标：MACD, KDJ, RSI, BOLL, OBV, CCI, DMA, TRIX 等
"""

import logging
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
import pandas as pd

try:
    import talib
    TALIB_AVAILABLE = True
except Exception as e:
    print(f"Warning: TA-Lib not available: {e}")
    TALIB_AVAILABLE = False
    talib = None

logger = logging.getLogger(__name__)


class MAType(Enum):
    """均线类型"""
    SMA = 0  # 简单移动平均
    EMA = 1  # 指数移动平均
    WMA = 2  # 加权移动平均
    DEMA = 3  # 双指数移动平均
    TEMA = 4  # 三指数移动平均
    TRIMA = 5  # 三角移动平均
    KAMA = 6  # 考夫曼自适应移动平均
    MAMA = 7  # MESA 自适应移动平均
    T3 = 8  # T3 移动平均


@dataclass
class IndicatorResult:
    """指标计算结果"""
    name: str  # 指标名称
    data: Dict[str, pd.Series]  # 指标数据
    params: Dict = field(default_factory=dict)  # 计算参数
    signal: str = "neutral"  # 信号：buy/sell/neutral
    strength: float = 0.0  # 信号强度 (0-100)


class TALibIndicators:
    """
    TA-Lib 技术指标计算器
    封装 TA-Lib 所有常用指标，提供统一的调用接口
    """

    def __init__(self):
        if not TALIB_AVAILABLE:
            logger.warning("TA-Lib 未安装，部分功能将不可用")

    # ==================== 趋势指标 ====================

    @staticmethod
    def ma(close: pd.Series, period: int = 20, matype: MAType = MAType.SMA) -> pd.Series:
        """
        移动平均线

        Args:
            close: 收盘价序列
            period: 周期
            matype: 均线类型

        Returns:
            移动平均线
        """
        if TALIB_AVAILABLE:
            if matype == MAType.SMA:
                return pd.Series(talib.SMA(close.values, timeperiod=period), index=close.index)
            elif matype == MAType.EMA:
                return pd.Series(talib.EMA(close.values, timeperiod=period), index=close.index)
            elif matype == MAType.WMA:
                return pd.Series(talib.WMA(close.values, timeperiod=period), index=close.index)
            elif matype == MAType.DEMA:
                return pd.Series(talib.DEMA(close.values, timeperiod=period), index=close.index)
            elif matype == MAType.TEMA:
                return pd.Series(talib.TEMA(close.values, timeperiod=period), index=close.index)
            else:
                return pd.Series(talib.SMA(close.values, timeperiod=period), index=close.index)
        else:
            return close.rolling(window=period).mean()

    @staticmethod
    def macd(close: pd.Series, fastperiod: int = 12, slowperiod: int = 26, signalperiod: int = 9) -> Dict[str, pd.Series]:
        """
        MACD - 异同移动平均线

        Args:
            close: 收盘价序列
            fastperiod: 快线周期
            slowperiod: 慢线周期
            signalperiod: 信号线周期

        Returns:
            包含 MACD, DIF, DEA 的字典
        """
        if TALIB_AVAILABLE:
            macd, signal, hist = talib.MACD(
                close.values,
                fastperiod=fastperiod,
                slowperiod=slowperiod,
                signalperiod=signalperiod
            )
            return {
                "macd": pd.Series(macd, index=close.index),
                "dif": pd.Series(macd - signal, index=close.index),
                "dea": pd.Series(signal, index=close.index),
                "hist": pd.Series(hist, index=close.index)
            }
        else:
            ema_fast = close.ewm(span=fastperiod, adjust=False).mean()
            ema_slow = close.ewm(span=slowperiod, adjust=False).mean()
            dif = ema_fast - ema_slow
            dea = dif.ewm(span=signalperiod, adjust=False).mean()
            return {
                "macd": dif - dea,
                "dif": dif,
                "dea": dea,
                "hist": (dif - dea)
            }

    @staticmethod
    def kdj(high: pd.Series, low: pd.Series, close: pd.Series,
            n: int = 9, m1: int = 3, m2: int = 3) -> Dict[str, pd.Series]:
        """
        KDJ - 随机指标

        Args:
            high: 最高价序列
            low: 最低价序列
            close: 收盘价序列
            n: RSV 计算周期
            m1: K 值平滑周期
            m2: D 值平滑周期

        Returns:
            包含 K, D, J 的字典
        """
        if TALIB_AVAILABLE:
            k, d = talib.STOCH(
                high.values,
                low.values,
                close.values,
                fastk_period=n,
                slowk_period=m1,
                slowk_matype=1,  # EMA
                slowd_period=m2,
                slowd_matype=1  # EMA
            )
            j = 3 * k - 2 * d
            return {
                "k": pd.Series(k, index=close.index),
                "d": pd.Series(d, index=close.index),
                "j": pd.Series(j, index=close.index)
            }
        else:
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
    def rsi(close: pd.Series, timeperiod: int = 14) -> Union[pd.Series, Dict[str, pd.Series]]:
        """
        RSI - 相对强弱指标

        Args:
            close: 收盘价序列
            timeperiod: 周期

        Returns:
            RSI 值，或包含多个周期的字典
        """
        if TALIB_AVAILABLE:
            rsi = talib.RSI(close.values, timeperiod=timeperiod)
            return pd.Series(rsi, index=close.index)
        else:
            delta = close.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=timeperiod).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=timeperiod).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi

    @staticmethod
    def boll(close: pd.Series, timeperiod: int = 20, nbdevup: float = 2.0, nbdevdn: float = 2.0) -> Dict[str, pd.Series]:
        """
        BOLL - 布林带

        Args:
            close: 收盘价序列
            timeperiod: 周期
            nbdevup: 上轨标准差倍数
            nbdevdn: 下轨标准差倍数

        Returns:
            包含 upper, middle, lower 的字典
        """
        if TALIB_AVAILABLE:
            upper, middle, lower = talib.BBANDS(
                close.values,
                timeperiod=timeperiod,
                nbdevup=nbdevup,
                nbdevdn=nbdevdn,
                matype=0  # SMA
            )
            return {
                "upper": pd.Series(upper, index=close.index),
                "middle": pd.Series(middle, index=close.index),
                "lower": pd.Series(lower, index=close.index)
            }
        else:
            middle = close.rolling(window=timeperiod).mean()
            std = close.rolling(window=timeperiod).std()
            upper = middle + nbdevup * std
            lower = middle - nbdevdn * std
            return {
                "upper": upper,
                "middle": middle,
                "lower": lower
            }

    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        OBV - 能量潮指标

        Args:
            close: 收盘价序列
            volume: 成交量序列

        Returns:
            OBV 值
        """
        if TALIB_AVAILABLE:
            obv = talib.OBV(close.values, volume.values)
            return pd.Series(obv, index=close.index)
        else:
            direction = np.sign(close.diff())
            obv = (volume * direction).cumsum()
            return obv

    # ==================== 动量指标 ====================

    @staticmethod
    def cci(high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        CCI - 顺势指标

        Args:
            high: 最高价
            low: 最低价
            close: 收盘价
            timeperiod: 周期

        Returns:
            CCI 值
        """
        if TALIB_AVAILABLE:
            cci = talib.CCI(high.values, low.values, close.values, timeperiod=timeperiod)
            return pd.Series(cci, index=close.index)
        else:
            tp = (high + low + close) / 3
            ma = tp.rolling(window=timeperiod).mean()
            mad = tp.rolling(window=timeperiod).apply(lambda x: np.abs(x - x.mean()).mean())
            cci = (tp - ma) / (0.015 * mad)
            return cci

    @staticmethod
    def kdjc(high: pd.Series, low: pd.Series, close: pd.Series, n: int = 9) -> pd.Series:
        """
        改进 KDJ 的 C 线（同花顺特色）
        C = (K + D + J) / 3
        """
        kdj = TALibIndicators.kdj(high, low, close, n=n)
        c = (kdj['k'] + kdj['d'] + kdj['j']) / 3
        return c

    @staticmethod
    def wr(high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        W%R - 威廉指标

        Args:
            high: 最高价
            low: 最低价
            close: 收盘价
            timeperiod: 周期

        Returns:
            W%R 值
        """
        if TALIB_AVAILABLE:
            wr = talib.WILLR(high.values, low.values, close.values, timeperiod=timeperiod)
            return pd.Series(wr, index=close.index)
        else:
            highest_high = high.rolling(window=timeperiod).max()
            lowest_low = low.rolling(window=timeperiod).min()
            wr = -100 * (highest_high - close) / (highest_high - lowest_low)
            return wr

    @staticmethod
    def arbr(high: pd.Series, low: pd.Series, close: pd.Series, open_: pd.Series, timeperiod: int = 26) -> Dict[str, pd.Series]:
        """
        ARBR - 人气意愿指标

        Args:
            high: 最高价
            low: 最低价
            close: 收盘价
            open_: 开盘价
            timeperiod: 周期

        Returns:
            包含 AR, BR 的字典
        """
        if TALIB_AVAILABLE:
            # TA-Lib 没有直接的 ARBR，用公式计算
            ar = talib.SUM(high.values - low.values, timeperiod) / talib.SUM(low.values - open_.values, timeperiod) * 100
            br = talib.SUM(np.maximum(0, high.values - close_.values), timeperiod) / talib.SUM(np.maximum(0, close_.values - low.values), timeperiod) * 100
            return {
                "ar": pd.Series(ar, index=close.index),
                "br": pd.Series(br, index=close.index)
            }
        else:
            h_l = high - low
            l_o = low - open_
            h_c = high - close
            c_l = close - low

            ar = (h_l.rolling(window=timeperiod).sum() / l_o.rolling(window=timeperiod).sum()) * 100
            br = (h_c.rolling(window=timeperiod).sum() / c_l.rolling(window=timeperiod).sum()) * 100

            return {
                "ar": ar,
                "br": br
            }

    # ==================== 成交量指标 ====================

    @staticmethod
    def obv_trend(close: pd.Series, volume: pd.Series, timeperiod: int = 30) -> pd.Series:
        """
        OBV 趋势线（OBV 的 MA）
        """
        obv = TALibIndicators.obv(close, volume)
        return obv.rolling(window=timeperiod).mean()

    @staticmethod
    def mfi(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        MFI - 资金流量指标

        Args:
            high: 最高价
            low: 最低价
            close: 收盘价
            volume: 成交量
            timeperiod: 周期

        Returns:
            MFI 值
        """
        if TALIB_AVAILABLE:
            mfi = talib.MFI(high.values, low.values, close.values, volume.values, timeperiod=timeperiod)
            return pd.Series(mfi, index=close.index)
        else:
            tp = (high + low + close) / 3
            money_flow = tp * volume
            delta = tp.diff()
            positive_flow = money_flow.where(delta > 0, 0).rolling(window=timeperiod).sum()
            negative_flow = money_flow.where(delta < 0, 0).rolling(window=timeperiod).sum()
            mfi = 100 - (100 / (1 + positive_flow / negative_flow))
            return mfi

    @staticmethod
    def vr(close: pd.Series, volume: pd.Series, timeperiod: int = 26) -> pd.Series:
        """
        VR - 成交量比率

        Args:
            close: 收盘价
            volume: 成交量
            timeperiod: 周期

        Returns:
            VR 值
        """
        delta = close.diff()
        up_vol = volume.where(delta > 0, 0)
        down_vol = volume.where(delta < 0, 0)

        up_sum = up_vol.rolling(window=timeperiod).sum()
        down_sum = down_vol.rolling(window=timeperiod).sum()

        vr = (up_sum / down_sum) * 100
        return vr

    # ==================== 波动率指标 ====================

    @staticmethod
    def atr(high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        ATR - 平均真实波幅

        Args:
            high: 最高价
            low: 最低价
            close: 收盘价
            timeperiod: 周期

        Returns:
            ATR 值
        """
        if TALIB_AVAILABLE:
            atr = talib.ATR(high.values, low.values, close.values, timeperiod=timeperiod)
            return pd.Series(atr, index=close.index)
        else:
            prev_close = close.shift(1)
            tr1 = high - low
            tr2 = (high - prev_close).abs()
            tr3 = (low - prev_close).abs()
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            atr = tr.rolling(window=timeperiod).mean()
            return atr

    @staticmethod
    def natr(high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        NATR - 归一化平均真实波幅

        Returns:
            NATR 值（百分比）
        """
        if TALIB_AVAILABLE:
            natr = talib.NATR(high.values, low.values, close.values, timeperiod=timeperiod)
            return pd.Series(natr, index=close.index)
        else:
            atr = TALibIndicators.atr(high, low, close, timeperiod)
            natr = (atr / close) * 100
            return natr

    # ==================== 其他指标 ====================

    @staticmethod
    def dma(close: pd.Series, timeperiod1: int = 10, timeperiod2: int = 50) -> Dict[str, pd.Series]:
        """
        DMA - 平行线差指标

        Args:
            close: 收盘价
            timeperiod1: 短期周期
            timeperiod2: 长期周期

        Returns:
            包含 DIF, DIFMA 的字典
        """
        dif = close.rolling(window=timeperiod1).mean() - close.rolling(window=timeperiod2).mean()
        difma = dif.rolling(window=10).mean()
        return {
            "dif": dif,
            "difma": difma
        }

    @staticmethod
    def trix(close: pd.Series, timeperiod: int = 12, signal_period: int = 9) -> Dict[str, pd.Series]:
        """
        TRIX - 三重指数平滑移动平均

        Args:
            close: 收盘价
            timeperiod: 周期
            signal_period: 信号线周期

        Returns:
            包含 TRIX, MATRIX 的字典
        """
        if TALIB_AVAILABLE:
            ema1 = talib.EMA(close.values, timeperiod=timeperiod)
            ema2 = talib.EMA(ema1, timeperiod=timeperiod)
            ema3 = talib.EMA(ema2, timeperiod=timeperiod)
            trix = ((ema3 - np.roll(ema3, 1)) / np.roll(ema3, 1)) * 100
            trix[0] = 0
            matrix = talib.EMA(trix, timeperiod=signal_period)
            return {
                "trix": pd.Series(trix, index=close.index),
                "matrix": pd.Series(matrix, index=close.index)
            }
        else:
            ema1 = close.ewm(span=timeperiod, adjust=False).mean()
            ema2 = ema1.ewm(span=timeperiod, adjust=False).mean()
            ema3 = ema2.ewm(span=timeperiod, adjust=False).mean()
            trix = ema3.pct_change() * 100
            matrix = trix.ewm(span=signal_period, adjust=False).mean()
            return {
                "trix": trix,
                "matrix": matrix
            }

    @staticmethod
    def BRAR(open_: pd.Series, high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 26) -> Dict[str, pd.Series]:
        """
        BRAR - 人气意愿指标（通达信版本）
        """
        h_c = high - close.shift(1)
        c_l = close.shift(1) - low

        br = (np.maximum(0, h_c).rolling(window=timeperiod).sum() /
              np.maximum(0, c_l).rolling(window=timeperiod).sum() * 100)

        h_o = high - open_
        o_l = open_ - low

        ar = (h_o.rolling(window=timeperiod).sum() /
              o_l.rolling(window=timeperiod).sum() * 100)

        return {
            "br": br,
            "ar": ar
        }

    @staticmethod
    def Asi(open_: pd.Series, high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
        """
        ASI - 振动升降指标
        """
        if TALIB_AVAILABLE:
            asi = talib.HT_TRENDMODE(close.values)
            return pd.Series(asi, index=close.index)
        else:
            # 简化实现
            prev_close = close.shift(1)
            prev_open = open_.shift(1)

            x1 = (close - prev_close) + (close - open_) / 2 + (prev_close - prev_open) / 4
            x2 = (close - open_).abs()
            x3 = (prev_close - prev_open).abs()
            x4 = np.maximum((high - prev_close).abs(), (low - prev_close).abs())

            asi = x1 / np.maximum(x2, x3, x4) * 100
            return asi.rolling(window=20).sum()

    # ==================== 综合指标计算 ====================

    def calculate_all(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        一次性计算所有常用指标

        Args:
            df: 包含 OHLCV 数据的 DataFrame

        Returns:
            包含所有指标的字典
        """
        required_cols = ['open', 'high', 'low', 'close', 'volume']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"缺少必需的列：{col}")

        close = df['close']
        high = df['high']
        low = df['low']
        open_ = df['open']
        volume = df['volume']

        results = {}

        # 趋势指标
        results['MA'] = pd.DataFrame({
            'MA5': self.ma(close, 5),
            'MA10': self.ma(close, 10),
            'MA20': self.ma(close, 20),
            'MA60': self.ma(close, 60)
        })

        results['MACD'] = self.macd(close)
        results['KDJ'] = self.kdj(high, low, close)
        results['RSI'] = pd.DataFrame({
            'RSI6': self.rsi(close, 6),
            'RSI12': self.rsi(close, 12),
            'RSI24': self.rsi(close, 24)
        })
        results['BOLL'] = self.boll(close)
        results['OBV'] = self.obv(close, volume)
        results['CCI'] = self.cci(high, low, close)
        results['WR'] = self.wr(high, low, close)
        results['ATR'] = self.atr(high, low, close)
        results['MFI'] = self.mfi(high, low, close, volume)

        logger.info(f"所有指标计算完成")
        return results


class SignalGenerator:
    """
    信号生成器
    基于技术指标生成买卖信号
    """

    @staticmethod
    def macd_signal(macd_data: Dict[str, pd.Series]) -> str:
        """
        MACD 信号

        Returns:
            'buy', 'sell', 'hold', 'neutral'
        """
        dif = macd_data['dif'].iloc[-1]
        dea = macd_data['dea'].iloc[-1]
        macd_bar = macd_data['hist'].iloc[-1]

        if dif > dea and macd_bar > 0:
            return "buy"
        elif dif < dea and macd_bar < 0:
            return "sell"
        else:
            return "neutral"

    @staticmethod
    def kdj_signal(kdj_data: Dict[str, pd.Series]) -> str:
        """
        KDJ 信号

        Returns:
            'buy', 'sell', 'hold', 'neutral'
        """
        k = kdj_data['k'].iloc[-1]
        d = kdj_data['d'].iloc[-1]
        j = kdj_data['j'].iloc[-1]

        if k < 20 and d < 20:  # 超卖区
            return "buy"
        elif k > 80 and d > 80:  # 超买区
            return "sell"
        elif k > d and k < 50:  # 金叉
            return "buy"
        elif k < d and k > 50:  # 死叉
            return "sell"
        else:
            return "neutral"

    @staticmethod
    def rsi_signal(rsi_series: pd.Series) -> str:
        """
        RSI 信号

        Returns:
            'buy', 'sell', 'hold', 'neutral'
        """
        rsi = rsi_series.iloc[-1]

        if rsi < 20:
            return "buy"
        elif rsi > 80:
            return "sell"
        else:
            return "neutral"

    @staticmethod
    def boll_signal(boll_data: Dict[str, pd.Series], close: pd.Series) -> str:
        """
        布林带信号

        Returns:
            'buy', 'sell', 'hold', 'neutral'
        """
        upper = boll_data['upper'].iloc[-1]
        lower = boll_data['lower'].iloc[-1]
        middle = boll_data['middle'].iloc[-1]
        current_close = close.iloc[-1]

        if current_close < lower:
            return "buy"
        elif current_close > upper:
            return "sell"
        elif current_close > middle:
            return "hold"
        else:
            return "neutral"

    @staticmethod
    def cci_signal(cci_series: pd.Series) -> str:
        """
        CCI 信号

        Returns:
            'buy', 'sell', 'hold', 'neutral'
        """
        cci = cci_series.iloc[-1]

        if cci < -100:
            return "buy"
        elif cci > 100:
            return "sell"
        else:
            return "neutral"


# ============== 导出函数 ==============

def create_indicator_engine() -> TALibIndicators:
    """创建指标引擎实例"""
    return TALibIndicators()


def get_all_indicators(df: pd.DataFrame) -> Dict:
    """获取所有指标"""
    engine = TALibIndicators()
    return engine.calculate_all(df)
