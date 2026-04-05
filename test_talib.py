"""
技术指标测试脚本
测试所有技术指标的计算和信号生成（使用增强版，不依赖 TA-Lib）
"""

import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "src"))

from technical_indicators_enhanced import TechnicalIndicators, SignalGenerator, create_indicator_engine


def generate_mock_data(days: int = 100) -> pd.DataFrame:
    """
    生成模拟 K 线数据用于测试

    Args:
        days: 天数

    Returns:
        包含 OHLCV 的 DataFrame
    """
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')

    # 生成随机价格走势
    np.random.seed(42)
    returns = np.random.randn(days).cumsum()
    close = pd.Series(100 * np.exp(returns), index=dates)

    # 生成开盘价（接近昨日收盘）
    open_ = close.shift(1) * (1 + np.random.randn(days) * 0.01)
    open_.iloc[0] = close.iloc[0]

    # 生成最高价和最低价
    high = np.maximum(open_, close) * (1 + np.random.rand(days) * 0.02)
    low = np.minimum(open_, close) * (1 - np.random.rand(days) * 0.02)

    # 生成成交量
    volume = pd.Series(np.random.randint(1000000, 10000000, days).astype(float), index=dates)

    df = pd.DataFrame({
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    }, index=dates)

    return df


def test_talib_indicators():
    """测试 TA-Lib 指标计算"""
    print("=" * 60)
    print("TA-Lib 技术指标测试")
    print("=" * 60)

    # 生成测试数据
    df = generate_mock_data(100)
    print(f"\n测试数据：{len(df)} 条 K 线")
    print(f"时间范围：{df.index[0].date()} 至 {df.index[-1].date()}")
    print(f"收盘价范围：{df['close'].min():.2f} - {df['close'].max():.2f}")

    # 创建指标引擎
    engine = create_indicator_engine()

    print("\n" + "=" * 60)
    print("1. 趋势指标测试")
    print("=" * 60)

    # 测试均线
    ma5 = engine.ma(df['close'], 5)
    ma20 = engine.ma(df['close'], 20)
    print(f"\nMA5 (最新): {ma5.iloc[-1]:.2f}")
    print(f"MA20 (最新): {ma20.iloc[-1]:.2f}")
    print(f"均线排列：{'多头' if ma5.iloc[-1] > ma20.iloc[-1] else '空头'}")

    # 测试 MACD
    macd_data = engine.macd(df['close'])
    print(f"\nMACD 指标:")
    print(f"  DIF: {macd_data['dif'].iloc[-1]:.4f}")
    print(f"  DEA: {macd_data['dea'].iloc[-1]:.4f}")
    print(f"  MACD 柱：{macd_data['hist'].iloc[-1]:.4f}")
    macd_sig = SignalGenerator.macd_signal(macd_data)
    print(f"  信号：{macd_sig}")

    # 测试 KDJ
    kdj_data = engine.kdj(df['high'], df['low'], df['close'])
    print(f"\nKDJ 指标:")
    print(f"  K: {kdj_data['k'].iloc[-1]:.2f}")
    print(f"  D: {kdj_data['d'].iloc[-1]:.2f}")
    print(f"  J: {kdj_data['j'].iloc[-1]:.2f}")
    kdj_sig = SignalGenerator.kdj_signal(kdj_data)
    print(f"  信号：{kdj_sig}")

    print("\n" + "=" * 60)
    print("2. 超买超卖指标测试")
    print("=" * 60)

    # 测试 RSI
    rsi = engine.rsi(df['close'], 14)
    print(f"\nRSI(14): {rsi.iloc[-1]:.2f}")
    rsi_sig = SignalGenerator.rsi_signal(rsi)
    print(f"  信号：{rsi_sig}")
    print(f"  状态：{'超买' if rsi.iloc[-1] > 70 else '超卖' if rsi.iloc[-1] < 30 else '中性'}")

    # 测试 CCI
    cci = engine.cci(df['high'], df['low'], df['close'])
    print(f"\nCCI(14): {cci.iloc[-1]:.2f}")
    cci_sig = SignalGenerator.cci_signal(cci)
    print(f"  信号：{cci_sig}")

    # 测试威廉指标
    wr = engine.wr(df['high'], df['low'], df['close'])
    print(f"\nW%R(14): {wr.iloc[-1]:.2f}")
    print(f"  状态：{'超买' if wr.iloc[-1] < -80 else '超卖' if wr.iloc[-1] > -20 else '中性'}")

    print("\n" + "=" * 60)
    print("3. 波动率指标测试")
    print("=" * 60)

    # 测试布林带
    boll_data = engine.boll(df['close'])
    print(f"\nBOLL(20, 2):")
    print(f"  上轨：{boll_data['upper'].iloc[-1]:.2f}")
    print(f"  中轨：{boll_data['middle'].iloc[-1]:.2f}")
    print(f"  下轨：{boll_data['lower'].iloc[-1]:.2f}")
    print(f"  当前价：{df['close'].iloc[-1]:.2f}")
    boll_sig = SignalGenerator.boll_signal(boll_data, df['close'])
    print(f"  信号：{boll_sig}")

    # 测试 ATR
    atr = engine.atr(df['high'], df['low'], df['close'])
    print(f"\nATR(14): {atr.iloc[-1]:.2f}")
    natr = engine.natr(df['high'], df['low'], df['close'])
    print(f"NATR(14): {natr.iloc[-1]:.2f}%")

    print("\n" + "=" * 60)
    print("4. 成交量指标测试")
    print("=" * 60)

    # 测试 OBV
    obv = engine.obv(df['close'], df['volume'])
    print(f"\nOBV: {obv.iloc[-1]:,.0f}")
    obv_trend = engine.obv_trend(df['close'], df['volume'])
    print(f"OBV 趋势线 (30): {obv_trend.iloc[-1]:,.0f}")

    # 测试 MFI
    mfi = engine.mfi(df['high'], df['low'], df['close'], df['volume'])
    print(f"\nMFI(14): {mfi.iloc[-1]:.2f}")
    print(f"  状态：{'超买' if mfi.iloc[-1] > 80 else '超卖' if mfi.iloc[-1] < 20 else '中性'}")

    print("\n" + "=" * 60)
    print("5. 其他指标测试")
    print("=" * 60)

    # 测试 DMA
    dma_data = engine.dma(df['close'])
    print(f"\nDMA(10, 50):")
    print(f"  DIF: {dma_data['dif'].iloc[-1]:.2f}")
    print(f"  DIFMA: {dma_data['difma'].iloc[-1]:.2f}")

    # 测试 TRIX
    trix_data = engine.trix(df['close'])
    print(f"\nTRIX(12, 9):")
    print(f"  TRIX: {trix_data['trix'].iloc[-1]:.4f}")
    print(f"  MATRIX: {trix_data['matrix'].iloc[-1]:.4f}")

    print("\n" + "=" * 60)
    print("6. 综合信号汇总")
    print("=" * 60)

    signals = {
        'MACD': macd_sig,
        'KDJ': kdj_sig,
        'RSI': rsi_sig,
        'CCI': cci_sig,
        'BOLL': boll_sig
    }

    buy_count = sum(1 for s in signals.values() if s == 'buy')
    sell_count = sum(1 for s in signals.values() if s == 'sell')
    neutral_count = sum(1 for s in signals.values() if s == 'neutral')

    print(f"\n买入信号：{buy_count} 个")
    print(f"卖出信号：{sell_count} 个")
    print(f"中性信号：{neutral_count} 个")

    # 综合判断
    if buy_count > sell_count + 2:
        overall = "强烈买入"
    elif buy_count > sell_count:
        overall = "谨慎买入"
    elif sell_count > buy_count + 2:
        overall = "强烈卖出"
    elif sell_count > buy_count:
        overall = "谨慎卖出"
    else:
        overall = "观望"

    print(f"\n综合建议：{overall}")

    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)

    return df, engine


def test_all_indicators_calculation():
    """测试一次性计算所有指标"""
    print("\n\n" + "=" * 60)
    print("批量计算所有指标测试")
    print("=" * 60)

    df = generate_mock_data(100)
    engine = create_indicator_engine()

    all_indicators = engine.calculate_all(df)

    print(f"\n已计算指标：{list(all_indicators.keys())}")

    for name, data in all_indicators.items():
        if isinstance(data, pd.DataFrame):
            print(f"\n{name}:")
            print(f"  列：{list(data.columns)}")
            print(f"  最新值：{data.iloc[-1].to_dict()}")
        else:
            print(f"\n{name}: {type(data)}")

    return all_indicators


if __name__ == "__main__":
    # 运行测试
    df, engine = test_talib_indicators()
    all_indicators = test_all_indicators_calculation()

    print("\n\n所有测试通过！✅")
