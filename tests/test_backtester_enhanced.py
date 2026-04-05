"""
策略回测框架增强测试
测试新增的绩效指标、HTML 报告生成和策略库功能
"""

import sys
sys.path.insert(0, 'src')

from backtester import Backtester, BacktestConfig, BacktestResult, StrategyLibrary
from stock_screener import IndicatorType, ConditionType
from unittest.mock import Mock


def test_sortino_ratio():
    """测试索提诺比率计算"""
    print("\n【测试索提诺比率】")
    backtester = Backtester()

    daily_returns = [0.01, -0.02, 0.015, -0.01, 0.02, -0.005, 0.03]
    sortino = backtester._calculate_sortino_ratio(daily_returns, 0.15, 0.03)

    assert sortino > 0, f"索提诺比率应该大于 0，得到：{sortino}"
    print(f"✓ 索提诺比率：{sortino:.2f}")


def test_max_drawdown_with_duration():
    """测试最大回撤和持续期"""
    print("\n【测试最大回撤】")
    backtester = Backtester()

    backtester.capital_curve = [100000, 105000, 110000, 108000, 105000, 103000, 107000, 115000, 120000]
    max_dd, duration = backtester._calculate_max_drawdown_with_duration()

    expected_dd = (110000 - 103000) / 110000
    assert abs(max_dd - expected_dd) < 0.001, f"最大回撤计算错误：{max_dd}"
    assert duration > 0, "回撤持续期应该大于 0"
    print(f"✓ 最大回撤：{max_dd:.2%}, 持续期：{duration}天")


def test_strategy_library():
    """测试策略库"""
    print("\n【测试策略库】")

    strategies = [
        ("双均线策略", StrategyLibrary.dual_ma_strategy()),
        ("MACD 金叉", StrategyLibrary.macd_golden_cross()),
        ("RSI 超卖", StrategyLibrary.rsi_oversold()),
        ("KDJ 金叉", StrategyLibrary.kdj_golden_cross()),
        ("量价确认", StrategyLibrary.volume_price_confirmation()),
        ("动量策略", StrategyLibrary.momentum_strategy()),
        ("布林带回归", StrategyLibrary.boll_mean_reversion()),
    ]

    for name, conditions in strategies:
        assert len(conditions) > 0, f"{name} 应该返回条件"
        print(f"✓ {name}: {len(conditions)}个条件")


def test_html_report():
    """测试 HTML 报告生成"""
    print("\n【测试 HTML 报告生成】")
    import tempfile
    import os

    backtester = Backtester()
    backtester.set_config(BacktestConfig(start_date="2024-01-01", end_date="2024-01-31"))

    result = BacktestResult(
        start_date="2024-01-01", end_date="2024-01-31",
        initial_capital=100000.0, final_capital=115000.0,
        total_return=0.15, annualized_return=2.85,
        benchmark_return=0.05, alpha=2.80,
        max_drawdown=0.08, max_drawdown_duration=5,
        volatility=0.25, sharpe_ratio=1.85,
        sortino_ratio=2.35, calmar_ratio=35.6,
        total_trades=20, win_rate=0.65,
        avg_win=2500.0, avg_loss=800.0,
        profit_factor=3.125, avg_holding_period=5.5,
        capital_curve=[100000, 105000, 110000, 108000, 115000],
        daily_returns=[0.05, 0.0476, -0.0182, 0.0648],
        trades=[]
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        report_path = os.path.join(tmpdir, "test_report.html")
        output_path = backtester.generate_report(result, report_path)

        assert os.path.exists(output_path), "报告文件未生成"
        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "策略回测报告" in content

    print(f"✓ HTML 报告生成成功")


if __name__ == "__main__":
    print("=" * 60)
    print("策略回测框架增强测试")
    print("=" * 60)

    try:
        test_sortino_ratio()
        test_max_drawdown_with_duration()
        test_strategy_library()
        test_html_report()

        print("\n" + "=" * 60)
        print("✅ 所有测试通过！")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
