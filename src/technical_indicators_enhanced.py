"""
技术指标计算模块 - 增强版
不依赖 TA-Lib，使用纯 pandas/numpy 实现所有技术指标
包含通达信 TDXQuant 支持的所有常用指标
"""

import logging
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class MAType(Enum):
    """均线类型"""
    SMA = "简单移动平均"
    EMA = "指数移动平均"
    WMA = "加权移动平均"
    DEMA = "双指数移动平均"
    TEMA = "三指数移动平均"
    TRIMA = "三角移动平均"
    KAMA = "考夫曼自适应移动平均"
    T3 = "T3 移动平均"


@dataclass
class IndicatorResult:
    """指标计算结果"""
    name: str
    data: Dict[str, pd.Series]
    params: Dict = field(default_factory=dict)
    signal: str = "neutral"
    strength: float = 0.0


class TechnicalIndicators:
    """
    专业技术指标计算器
    完整实现通达信 TDXQuant 支持的所有技术指标
    """

    # ==================== 趋势指标 ====================

    @staticmethod
    def ma(close: pd.Series, period: int = 20, matype: MAType = MAType.SMA) -> pd.Series:
        """
        移动平均线 Moving Average

        通达信公式：MA(CLOSE, N)
        """
        if matype == MAType.SMA:
            return close.rolling(window=period).mean()
        elif matype == MAType.EMA:
            return close.ewm(span=period, adjust=False).mean()
        elif matype == MAType.WMA:
            weights = np.arange(1, period + 1)
            return close.rolling(window=period).apply(
                lambda x: np.dot(x, weights) / weights.sum(), raw=True
            )
        elif matype == MAType.DEMA:
            ema1 = close.ewm(span=period, adjust=False).mean()
            ema2 = ema1.ewm(span=period, adjust=False).mean()
            return 2 * ema1 - ema2
        elif matype == MAType.TEMA:
            ema1 = close.ewm(span=period, adjust=False).mean()
            ema2 = ema1.ewm(span=period, adjust=False).mean()
            ema3 = ema2.ewm(span=period, adjust=False).mean()
            return 3 * ema1 - 3 * ema2 + ema3
        else:
            return close.rolling(window=period).mean()

    @staticmethod
    def macd(close: pd.Series, fastperiod: int = 12, slowperiod: int = 26, signalperiod: int = 9) -> Dict[str, pd.Series]:
        """
        MACD - 异同移动平均线

        通达信公式：
        DIF:EMA(CLOSE,12)-EMA(CLOSE,26)
        DEA:EMA(DIF,9)
        MACD:(DIF-DEA)*2
        """
        ema_fast = close.ewm(span=fastperiod, adjust=False).mean()
        ema_slow = close.ewm(span=slowperiod, adjust=False).mean()
        dif = ema_fast - ema_slow
        dea = dif.ewm(span=signalperiod, adjust=False).mean()
        macd_bar = (dif - dea) * 2

        return {
            "macd": macd_bar,
            "dif": dif,
            "dea": dea,
            "hist": macd_bar  # 直方图
        }

    @staticmethod
    def kdj(high: pd.Series, low: pd.Series, close: pd.Series,
            n: int = 9, m1: int = 3, m2: int = 3) -> Dict[str, pd.Series]:
        """
        KDJ - 随机指标

        通达信公式：
        RSV:=(CLOSE-LLV(LOW,N))/(HHV(HIGH,N)-LLV(LOW,N))*100
        K:SMA(RSV,M1,1)
        D:SMA(K,M2,1)
        J:3*K-2*D

        返回值范围：K/D 0-100, J 可超出范围
        """
        lowest_low = low.rolling(window=n).min()
        highest_high = high.rolling(window=n).max()

        # 避免除以 0
        denominator = highest_high - lowest_low
        rsv = (close - lowest_low) / denominator * 100
        rsv = rsv.where(denominator != 0, 50.0)

        # SMA 平滑 (通达信的 SMA 等同于简单移动平均)
        k = rsv.rolling(window=m1).mean()
        d = k.rolling(window=m2).mean()
        j = 3 * k - 2 * d

        # 边界值检查：K/D 在 0-100 范围内
        k = k.clip(0, 100)
        d = d.clip(0, 100)

        return {
            "k": k,
            "d": d,
            "j": j
        }

    @staticmethod
    def rsi(close: pd.Series, period: int = 14) -> Union[pd.Series, Dict[str, pd.Series]]:
        """
        RSI - 相对强弱指标

        通达信公式：
        LC:=REF(CLOSE,1)
        RSI1:SMA(MAX(CLOSE-LC,0),N1,1)/SMA(ABS(CLOSE-LC),N1,1)*100

        返回值范围：0-100
        """
        delta = close.diff()
        gain = delta.where(delta > 0, 0)
        loss = (-delta).where(delta < 0, 0)

        # 使用通达信的 SMA 算法
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()

        # 避免除以 0
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))

        # 边界值检查：确保返回值在 0-100 范围内
        rsi = rsi.clip(0, 100)

        # 填充 NaN 值（初始 window 数据不足产生的 NaN）
        rsi = rsi.fillna(50.0)

        return rsi

    @staticmethod
    def boll(close: pd.Series, timeperiod: int = 20, nbdevup: float = 2.0, nbdevdn: float = 2.0) -> Dict[str, pd.Series]:
        """
        BOLL - 布林带

        通达信公式：
        MID:MA(CLOSE,N)
        UPPER:MID+STD(CLOSE,N)*P
        LOWER:MID-STD(CLOSE,N)*P
        """
        middle = close.rolling(window=timeperiod).mean()
        std = close.rolling(window=timeperiod).std()
        upper = middle + nbdevup * std
        lower = middle - nbdevdn * std

        # 计算带宽和位置
        bandwidth = (upper - lower) / middle.replace(0, np.nan) * 100
        percent_b = (close - lower) / (upper - lower).replace(0, np.nan)

        # percent_b 通常在 0-1 之间，但可能超出
        percent_b = percent_b.fillna(0.5)  # 无法计算时设为中间值

        return {
            "upper": upper,
            "middle": middle,
            "lower": lower,
            "bandwidth": bandwidth,
            "percent_b": percent_b
        }

    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        OBV - 能量潮指标

        通达信公式：
        OBV:SUM(IF(CLOSE>REF(CLOSE,1),VOL,IF(CLOSE<REF(CLOSE,1),-VOL,0)),0)
        """
        prev_close = close.shift(1)
        direction = np.sign(close - prev_close)
        obv = (volume * direction).cumsum()
        return obv

    # ==================== 动量指标 ====================

    @staticmethod
    def cci(high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        CCI - 顺势指标

        通达信公式：
        TYP:=(HIGH+LOW+CLOSE)/3
        CCI:(TYP-MA(TYP,N))/(0.015*AVEDEV(TYP,N))

        返回值范围：通常 -100 到 +100，但可能超出
        """
        tp = (high + low + close) / 3
        ma = tp.rolling(window=timeperiod).mean()
        mad = tp.rolling(window=timeperiod).apply(
            lambda x: np.abs(x - x.mean()).mean(), raw=False
        )

        # 避免除以 0
        cci = (tp - ma) / (0.015 * mad.replace(0, np.nan))

        return cci

    @staticmethod
    def wr(high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        W%R - 威廉指标

        通达信公式：
        WR:(HHV(HIGH,N)-CLOSE)/(HHV(HIGH,N)-LLV(LOW,N))*100

        返回值范围：0-100，数值越大表示越超卖
        """
        highest_high = high.rolling(window=timeperiod).max()
        lowest_low = low.rolling(window=timeperiod).min()

        denominator = highest_high - lowest_low

        # 使用 pandas 的 where 处理除以 0 的情况，保持 Series 类型
        wr = (highest_high - close) / denominator * 100
        wr = wr.where(denominator != 0, 50.0)

        # 边界值检查：确保返回值在 0-100 范围内
        wr = wr.clip(0, 100)

        # 填充 NaN 值
        wr = wr.fillna(50.0)

        return wr

    @staticmethod
    def roc(close: pd.Series, timeperiod: int = 12) -> pd.Series:
        """
        ROC - 变动率指标

        通达信公式：
        ROC:(CLOSE-REF(CLOSE,N))/REF(CLOSE,N)*100
        """
        roc = (close - close.shift(timeperiod)) / close.shift(timeperiod) * 100
        return roc

    @staticmethod
    def mom(close: pd.Series, timeperiod: int = 10) -> pd.Series:
        """
        MOM - 动量指标

        通达信公式：
        MOM:CLOSE-REF(CLOSE,N)
        """
        mom = close - close.shift(timeperiod)
        return mom

    @staticmethod
    def arbr(open_: pd.Series, high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 26) -> Dict[str, pd.Series]:
        """
        ARBR - 人气意愿指标

        通达信公式：
        AR:SUM(HIGH-OPEN,N)/SUM(OPEN-LOW,N)*100
        BR:SUM(MAX(0,HIGH-REF(CLOSE,1)),N)/SUM(MAX(0,REF(CLOSE,1)-LOW),N)*100
        """
        # AR - 人气指标
        h_o = high - open_
        o_l = open_ - low
        ar = (h_o.rolling(window=timeperiod).sum() /
              o_l.rolling(window=timeperiod).sum() * 100)

        # BR - 意愿指标
        prev_close = close.shift(1)
        h_c = high - prev_close
        c_l = prev_close - low

        br = (np.maximum(0, h_c).rolling(window=timeperiod).sum() /
              np.maximum(0, c_l).rolling(window=timeperiod).sum() * 100)

        return {
            "ar": ar,
            "br": br
        }

    # ==================== 成交量指标 ====================

    @staticmethod
    def mfi(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        MFI - 资金流量指标

        通达信公式：
        TYP:=(HIGH+LOW+CLOSE)/3
        MF:IF(TYP>REF(TYP,1),TYP*VOL,0)
        MFI:SUM(MF,N)/SUM(MF,N)*100

        返回值范围：0-100
        """
        tp = (high + low + close) / 3
        money_flow = tp * volume

        delta = tp.diff()
        positive_flow = money_flow.where(delta > 0, 0).rolling(window=timeperiod).sum()
        negative_flow = money_flow.where(delta < 0, 0).rolling(window=timeperiod).sum()

        # 避免除以 0
        mfi = 100 - (100 / (1 + positive_flow / negative_flow.replace(0, np.nan)))

        # 边界值检查
        mfi = mfi.clip(0, 100)

        return mfi

    @staticmethod
    def vr(close: pd.Series, volume: pd.Series, timeperiod: int = 26) -> pd.Series:
        """
        VR - 成交量比率

        通达信公式：
        VR:SUM(IF(CLOSE>REF(CLOSE,1),VOL,0),N)/SUM(IF(CLOSE<REF(CLOSE,1),VOL,0),N)*100

        返回值范围：通常 0-300，但可能超出
        """
        delta = close.diff()
        up_vol = volume.where(delta > 0, 0)
        down_vol = volume.where(delta < 0, 0)

        up_sum = up_vol.rolling(window=timeperiod).sum()
        down_sum = down_vol.rolling(window=timeperiod).sum()

        # 避免除以 0
        vr = (up_sum / down_sum.replace(0, np.nan)) * 100

        # 边界值检查：VR 通常为正值
        vr = vr.clip(0, None)

        return vr

    @staticmethod
    def obv_trend(close: pd.Series, volume: pd.Series, timeperiod: int = 30) -> pd.Series:
        """
        OBV 趋势线
        """
        obv = TechnicalIndicators.obv(close, volume)
        return obv.rolling(window=timeperiod).mean()

    # ==================== 波动率指标 ====================

    @staticmethod
    def atr(high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 14) -> pd.Series:
        """
        ATR - 平均真实波幅

        通达信公式：
        TR:MAX(MAX(HIGH-LOW,ABS(HIGH-REF(CLOSE,1))),ABS(LOW-REF(CLOSE,1)))
        ATR:MA(TR,N)
        """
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
        """
        atr = TechnicalIndicators.atr(high, low, close, timeperiod)
        natr = (atr / close) * 100
        return natr

    @staticmethod
    def keltner(high: pd.Series, low: pd.Series, close: pd.Series, timeperiod: int = 20, multiplier: float = 2.0) -> Dict[str, pd.Series]:
        """
        肯特纳通道 (Keltner Channel)
        """
        middle = close.ewm(span=timeperiod, adjust=False).mean()
        atr = TechnicalIndicators.atr(high, low, close, timeperiod)
        upper = middle + multiplier * atr
        lower = middle - multiplier * atr
        return {
            "upper": upper,
            "middle": middle,
            "lower": lower
        }

    # ==================== 其他指标 ====================

    @staticmethod
    def dma(close: pd.Series, timeperiod1: int = 10, timeperiod2: int = 50) -> Dict[str, pd.Series]:
        """
        DMA - 平行线差指标

        通达信公式：
        DIF:MA(CLOSE,SHORT)-MA(CLOSE,LONG)
        DIFMA:MA(DIF,M)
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

        通达信公式：
        MTR:EMA(EMA(EMA(CLOSE,N),N),N)
        TRIX:(MTR-REF(MTR,1))/REF(MTR,1)*100
        TRMA:MA(TRIX,M)
        """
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
    def Asi(open_: pd.Series, high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
        """
        ASI - 振动升降指标
        """
        prev_close = close.shift(1)
        prev_open = open_.shift(1)

        x1 = (close - prev_close) + (close - open_) / 2 + (prev_close - prev_open) / 4
        x2 = (close - open_).abs()
        x3 = (prev_close - prev_open).abs()
        x4 = np.maximum((high - prev_close).abs(), (low - prev_close).abs())

        asi = x1 / np.maximum(x2, np.maximum(x3, x4)) * 100
        return asi.rolling(window=20).sum()

    @staticmethod
    def vr_arbr(open_: pd.Series, high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series, timeperiod: int = 26) -> Dict:
        """
        VR + ARBR 组合指标
        """
        vr = TechnicalIndicators.vr(close, volume, timeperiod)
        arbr = TechnicalIndicators.arbr(open_, high, low, close, timeperiod)
        return {
            "vr": vr,
            "ar": arbr["ar"],
            "br": arbr["br"]
        }

    @staticmethod
    def bbi(close: pd.Series) -> pd.Series:
        """
        BBI - 多空均线

        通达信公式：
        BBI:(MA(CLOSE,3)+MA(CLOSE,6)+MA(CLOSE,12)+MA(CLOSE,24))/4
        """
        ma3 = close.rolling(window=3).mean()
        ma6 = close.rolling(window=6).mean()
        ma12 = close.rolling(window=12).mean()
        ma24 = close.rolling(window=24).mean()
        bbi = (ma3 + ma6 + ma12 + ma24) / 4
        return bbi

    @staticmethod
    def vwap(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        VWAP - 成交量加权平均价格
        """
        tp = (high + low + close) / 3
        vwap = (tp * volume).cumsum() / volume.cumsum()
        return vwap

    @staticmethod
    def psyl(close: pd.Series, timeperiod: int = 12) -> pd.Series:
        """
        PSY - 心理线指标

        通达信公式：
        PSY:COUNT(CLOSE>REF(CLOSE,1),N)/N*100
        """
        delta = close.diff()
        up_days = (delta > 0).rolling(window=timeperiod).sum()
        psy = up_days / timeperiod * 100
        return psy

    # ==================== 综合指标计算 ====================

    def calculate_all(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        一次性计算所有常用指标

        Args:
            df: 包含 OHLCV 数据的 DataFrame，列名：open, high, low, close, volume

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
        results['DMA'] = self.dma(close)
        results['TRIX'] = self.trix(close)
        results['ARBR'] = self.arbr(open_, high, low, close)
        results['VR'] = self.vr(close, volume)
        results['PSY'] = self.psyl(close)
        results['BBI'] = self.bbi(close)

        logger.info(f"所有指标计算完成，共 {len(results)} 个指标")
        return results


class SignalGenerator:
    """
    信号生成器
    基于技术指标生成买卖信号

    所有信号生成方法都包含数据有效性验证
    """

    @staticmethod
    def _validate_series(series: pd.Series, min_length: int = 2) -> bool:
        """验证数据系列是否有效"""
        if series is None or len(series) < min_length:
            return False
        if series.isnull().all():
            return False
        return True

    @staticmethod
    def _safe_get_value(series: pd.Series, default: float = 0.0) -> float:
        """安全获取最后一个有效值"""
        try:
            val = series.iloc[-1]
            return default if pd.isna(val) else float(val)
        except (IndexError, TypeError):
            return default

    @staticmethod
    def macd_signal(macd_data: Dict[str, pd.Series]) -> str:
        """
        MACD 信号

        Returns:
            'strong_buy', 'buy', 'sell', 'strong_sell', 'neutral'
        """
        # 数据验证
        if not macd_data or 'dif' not in macd_data or 'dea' not in macd_data:
            return "neutral"

        dif = SignalGenerator._safe_get_value(macd_data['dif'])
        dea = SignalGenerator._safe_get_value(macd_data['dea'])
        macd_bar = SignalGenerator._safe_get_value(macd_data['hist'])

        # 金叉且 MACD 柱为正
        if dif > dea and macd_bar > 0:
            if dif > 0 and dea > 0:
                return "strong_buy"  # 水上金叉
            else:
                return "buy"  # 水下金叉
        # 死叉且 MACD 柱为负
        elif dif < dea and macd_bar < 0:
            if dif < 0 and dea < 0:
                return "strong_sell"  # 水下死叉
            else:
                return "sell"  # 水上死叉
        else:
            return "neutral"

    @staticmethod
    def kdj_signal(kdj_data: Dict[str, pd.Series]) -> str:
        """
        KDJ 信号
        """
        # 数据验证
        if not kdj_data or 'k' not in kdj_data or 'd' not in kdj_data:
            return "neutral"

        k = SignalGenerator._safe_get_value(kdj_data['k'])
        d = SignalGenerator._safe_get_value(kdj_data['d'])
        j = SignalGenerator._safe_get_value(kdj_data['j'])

        # 超卖区金叉
        if k < 20 and d < 20 and k > d:
            return "strong_buy"
        elif k < 20 and d < 20:
            return "buy"
        # 超买区死叉
        elif k > 80 and d > 80 and k < d:
            return "strong_sell"
        elif k > 80 and d > 80:
            return "sell"
        # 普通金叉/死叉
        elif k > d and k < 50:
            return "buy"
        elif k < d and k > 50:
            return "sell"
        else:
            return "neutral"

    @staticmethod
    def rsi_signal(rsi_series: pd.Series) -> str:
        """
        RSI 信号
        """
        # 数据验证
        if not SignalGenerator._validate_series(rsi_series):
            return "neutral"

        rsi = SignalGenerator._safe_get_value(rsi_series)

        if rsi < 20:
            return "strong_buy"
        elif rsi < 30:
            return "buy"
        elif rsi > 80:
            return "strong_sell"
        elif rsi > 70:
            return "sell"
        else:
            return "neutral"

    @staticmethod
    def boll_signal(boll_data: Dict[str, pd.Series], close: pd.Series) -> str:
        """
        布林带信号
        """
        # 数据验证
        if not boll_data or not SignalGenerator._validate_series(close):
            return "neutral"

        try:
            upper = boll_data['upper'].iloc[-1]
            lower = boll_data['lower'].iloc[-1]
            middle = boll_data['middle'].iloc[-1]
            current_close = close.iloc[-1]

            # 检查 NaN 值
            if pd.isna(upper) or pd.isna(lower) or pd.isna(middle) or pd.isna(current_close):
                return "neutral"

            if current_close < lower:
                return "buy"  # 触及下轨，可能反弹
            elif current_close > upper:
                return "sell"  # 触及上轨，可能回调
            elif current_close > middle:
                return "hold"  # 中轨上方，偏多
            else:
                return "neutral"
        except (KeyError, IndexError):
            return "neutral"

    @staticmethod
    def cci_signal(cci_series: pd.Series) -> str:
        """
        CCI 信号
        """
        # 数据验证
        if not SignalGenerator._validate_series(cci_series):
            return "neutral"

        cci = SignalGenerator._safe_get_value(cci_series)

        if cci < -100:
            return "buy"
        elif cci > 100:
            return "sell"
        else:
            return "neutral"

    @staticmethod
    def multi_signal(signals: Dict[str, str]) -> Dict:
        """
        综合多个指标信号生成总建议

        Args:
            signals: 各指标的信号字典

        Returns:
            综合信号结果
        """
        score = 0
        weights = {
            'MACD': 2,
            'KDJ': 1.5,
            'RSI': 1.5,
            'BOLL': 1,
            'CCI': 1
        }

        signal_map = {
            'strong_buy': 2,
            'buy': 1,
            'hold': 0,
            'neutral': 0,
            'sell': -1,
            'strong_sell': -2
        }

        for indicator, signal in signals.items():
            weight = weights.get(indicator, 1)
            score += signal_map.get(signal, 0) * weight

        if score >= 3:
            recommendation = "强烈买入"
        elif score >= 1:
            recommendation = "谨慎买入"
        elif score <= -3:
            recommendation = "强烈卖出"
        elif score <= -1:
            recommendation = "谨慎卖出"
        else:
            recommendation = "观望"

        return {
            'score': score,
            'recommendation': recommendation,
            'signals': signals
        }


# ============== 导出函数 ==============

def create_indicator_engine() -> TechnicalIndicators:
    """创建指标引擎实例"""
    return TechnicalIndicators()


def get_all_indicators(df: pd.DataFrame) -> Dict:
    """获取所有指标"""
    engine = TechnicalIndicators()
    return engine.calculate_all(df)
