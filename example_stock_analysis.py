"""
股票技术分析示例
演示如何使用技术指标进行完整的股票分析
"""

import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "src"))

from technical_indicators_enhanced import TechnicalIndicators, SignalGenerator, create_indicator_engine


def analyze_stock(symbol: str, df: pd.DataFrame) -> dict:
    """
    对单只股票进行完整的技术分析

    Args:
        symbol: 股票代码
        df: K 线数据 (包含 open, high, low, close, volume 列)

    Returns:
        分析报告字典
    """
    engine = create_indicator_engine()
    report = {
        'symbol': symbol,
        'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'price_data': {},
        'trend_indicators': {},
        'momentum_indicators': {},
        'volume_indicators': {},
        'volatility_indicators': {},
        'signals': {},
        'summary': {}
    }

    close = df['close']
    high = df['high']
    low = df['low']
    open_ = df['open']
    volume = df['volume']

    # ========== 价格数据 ==========
    report['price_data'] = {
        'current_price': close.iloc[-1],
        'change_5d': (close.iloc[-1] / close.iloc[-5] - 1) * 100 if len(close) > 5 else 0,
        'change_20d': (close.iloc[-1] / close.iloc[-20] - 1) * 100 if len(close) > 20 else 0,
        'high_20d': high.iloc[-20:].max(),
        'low_20d': low.iloc[-20:].min(),
    }

    # ========== 趋势指标 ==========
    # 均线系统
    ma5 = engine.ma(close, 5)
    ma10 = engine.ma(close, 10)
    ma20 = engine.ma(close, 20)
    ma60 = engine.ma(close, 60)

    report['trend_indicators']['MA'] = {
        'MA5': ma5.iloc[-1],
        'MA10': ma10.iloc[-1],
        'MA20': ma20.iloc[-1],
        'MA60': ma60.iloc[-1],
        'pattern': '多头排列' if ma5.iloc[-1] > ma10.iloc[-1] > ma20.iloc[-1] else '空头排列' if ma5.iloc[-1] < ma10.iloc[-1] < ma20.iloc[-1] else '混乱'
    }

    # MACD
    macd_data = engine.macd(close)
    report['trend_indicators']['MACD'] = {
        'DIF': macd_data['dif'].iloc[-1],
        'DEA': macd_data['dea'].iloc[-1],
        'MACD': macd_data['hist'].iloc[-1],
        'trend': '金叉' if macd_data['dif'].iloc[-1] > macd_data['dea'].iloc[-1] else '死叉'
    }

    # 布林带
    boll_data = engine.boll(close)
    report['trend_indicators']['BOLL'] = {
        'upper': boll_data['upper'].iloc[-1],
        'middle': boll_data['middle'].iloc[-1],
        'lower': boll_data['lower'].iloc[-1],
        'position': '上轨上方' if close.iloc[-1] > boll_data['upper'].iloc[-1] else
                    '中轨上方' if close.iloc[-1] > boll_data['middle'].iloc[-1] else
                    '下轨上方' if close.iloc[-1] > boll_data['lower'].iloc[-1] else '下轨下方'
    }

    # ========== 动量指标 ==========
    # KDJ
    kdj_data = engine.kdj(high, low, close)
    report['momentum_indicators']['KDJ'] = {
        'K': kdj_data['k'].iloc[-1],
        'D': kdj_data['d'].iloc[-1],
        'J': kdj_data['j'].iloc[-1],
        'status': '超卖' if kdj_data['k'].iloc[-1] < 20 else '超买' if kdj_data['k'].iloc[-1] > 80 else '中性'
    }

    # RSI
    rsi6 = engine.rsi(close, 6)
    rsi12 = engine.rsi(close, 12)
    rsi24 = engine.rsi(close, 24)
    report['momentum_indicators']['RSI'] = {
        'RSI6': rsi6.iloc[-1],
        'RSI12': rsi12.iloc[-1],
        'RSI24': rsi24.iloc[-1],
        'status': '超卖' if rsi6.iloc[-1] < 30 else '超买' if rsi6.iloc[-1] > 70 else '中性'
    }

    # CCI
    cci = engine.cci(high, low, close)
    report['momentum_indicators']['CCI'] = {
        'CCI': cci.iloc[-1],
        'status': '超卖' if cci.iloc[-1] < -100 else '超买' if cci.iloc[-1] > 100 else '中性'
    }

    # 威廉指标
    wr = engine.wr(high, low, close)
    report['momentum_indicators']['WR'] = {
        'WR': wr.iloc[-1],
        'status': '超卖' if wr.iloc[-1] > -20 else '超买' if wr.iloc[-1] < -80 else '中性'
    }

    # ========== 成交量指标 ==========
    obv = engine.obv(close, volume)
    obv_trend = engine.obv_trend(close, volume, 30)
    mfi = engine.mfi(high, low, close, volume)

    report['volume_indicators'] = {
        'OBV': obv.iloc[-1],
        'OBV_TREND': obv_trend.iloc[-1],
        'OBV_STATUS': '资金流入' if obv.iloc[-1] > obv_trend.iloc[-1] else '资金流出',
        'MFI': mfi.iloc[-1],
        'MFI_STATUS': '超买' if mfi.iloc[-1] > 80 else '超卖' if mfi.iloc[-1] < 20 else '中性'
    }

    # ========== 波动率指标 ==========
    atr = engine.atr(high, low, close)
    natr = engine.natr(high, low, close)

    report['volatility_indicators'] = {
        'ATR': atr.iloc[-1],
        'NATR': natr.iloc[-1],
        'volatility': '高波动' if natr.iloc[-1] > 50 else '中等波动' if natr.iloc[-1] > 20 else '低波动'
    }

    # ========== 信号生成 ==========
    report['signals'] = {
        'MACD': SignalGenerator.macd_signal(macd_data),
        'KDJ': SignalGenerator.kdj_signal(kdj_data),
        'RSI': SignalGenerator.rsi_signal(rsi6),
        'BOLL': SignalGenerator.boll_signal(boll_data, close),
        'CCI': SignalGenerator.cci_signal(cci)
    }

    # ========== 综合总结 ==========
    multi_signal_result = SignalGenerator.multi_signal(report['signals'])
    report['summary'] = {
        'recommendation': multi_signal_result['recommendation'],
        'score': multi_signal_result['score'],
        'confidence': '高' if abs(multi_signal_result['score']) > 4 else '中' if abs(multi_signal_result['score']) > 2 else '低'
    }

    return report


def print_report(report: dict):
    """打印分析报告"""
    print("\n" + "=" * 70)
    print(f"股票技术分析报告 - {report['symbol']}")
    print(f"分析时间：{report['analysis_time']}")
    print("=" * 70)

    # 价格数据
    print("\n📊 价格数据")
    print(f"  当前价格：{report['price_data']['current_price']:.2f}")
    print(f"  5 日涨跌：{report['price_data']['change_5d']:+.2f}%")
    print(f"  20 日涨跌：{report['price_data']['change_20d']:+.2f}%")
    print(f"  20 日最高：{report['price_data']['high_20d']:.2f}")
    print(f"  20 日最低：{report['price_data']['low_20d']:.2f}")

    # 趋势指标
    print("\n📈 趋势指标")
    ma = report['trend_indicators']['MA']
    print(f"  均线系统：{ma['pattern']}")
    print(f"    MA5: {ma['MA5']:.2f}, MA10: {ma['MA10']:.2f}, MA20: {ma['MA20']:.2f}, MA60: {ma['MA60']:.2f}")

    macd = report['trend_indicators']['MACD']
    print(f"  MACD: {macd['trend']} (DIF={macd['DIF']:.4f}, DEA={macd['DEA']:.4f})")

    boll = report['trend_indicators']['BOLL']
    print(f"  布林带：{boll['position']} (中轨={boll['middle']:.2f})")

    # 动量指标
    print("\n⚡ 动量指标")
    kdj = report['momentum_indicators']['KDJ']
    print(f"  KDJ: K={kdj['K']:.2f}, D={kdj['D']:.2f}, J={kdj['J']:.2f} - {kdj['status']}")

    rsi = report['momentum_indicators']['RSI']
    print(f"  RSI: RSI6={rsi['RSI6']:.2f}, RSI12={rsi['RSI12']:.2f}, RSI24={rsi['RSI24']:.2f} - {rsi['status']}")

    cci = report['momentum_indicators']['CCI']
    print(f"  CCI: {cci['CCI']:.2f} - {cci['status']}")

    wr = report['momentum_indicators']['WR']
    print(f"  W%R: {wr['WR']:.2f} - {wr['status']}")

    # 成交量指标
    print("\n💰 成交量指标")
    vol = report['volume_indicators']
    print(f"  OBV: {vol['OBV_STATUS']} (OBV={vol['OBV']:,.0f})")
    print(f"  MFI: {vol['MFI']:.2f} - {vol['MFI_STATUS']}")

    # 波动率指标
    print("\n📊 波动率指标")
    volat = report['volatility_indicators']
    print(f"  ATR: {volat['ATR']:.2f}, NATR: {volat['NATR']:.2f}% - {volat['volatility']}")

    # 信号汇总
    print("\n🎯 信号汇总")
    for indicator, signal in report['signals'].items():
        signal_emoji = "🟢" if signal in ['buy', 'strong_buy'] else "🔴" if signal in ['sell', 'strong_sell'] else "⚪"
        print(f"  {indicator}: {signal_emoji} {signal}")

    # 综合建议
    print("\n" + "=" * 70)
    print("📋 综合建议")
    print(f"  建议：{report['summary']['recommendation']}")
    print(f"  评分：{report['summary']['score']:+.1f}")
    print(f"  置信度：{report['summary']['confidence']}")
    print("=" * 70)


def main():
    """主函数 - 演示分析"""
    print("股票技术分析系统 - 示例演示")
    print("=" * 70)

    # 生成模拟数据
    np.random.seed(42)
    dates = pd.date_range(end=datetime.now(), periods=100, freq='D')
    returns = np.random.randn(100).cumsum()
    close = pd.Series(100 * np.exp(returns), index=dates)
    open_ = close.shift(1) * (1 + np.random.randn(100) * 0.01)
    open_.iloc[0] = close.iloc[0]
    high = np.maximum(open_, close) * (1 + np.random.rand(100) * 0.02)
    low = np.minimum(open_, close) * (1 - np.random.rand(100) * 0.02)
    volume = pd.Series(np.random.randint(1000000, 10000000, 100).astype(float), index=dates)

    df = pd.DataFrame({
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    # 进行分析
    report = analyze_stock("600519.SH (示例)", df)
    print_report(report)

    print("\n\n✅ 分析完成！")
    print("\n提示：可以修改代码连接真实的通达信数据源进行实时分析")


if __name__ == "__main__":
    main()
