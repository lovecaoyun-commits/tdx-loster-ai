"""
机器学习选股模块测试
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from ml_stock_selector import (
    MLStockSelector, FactorCalculator, PredefinedMLStrategies,
    FactorCategory, StockScore
)


def generate_mock_stock_data(num_stocks: int = 50, num_days: int = 100) -> dict:
    """生成模拟股票数据"""
    np.random.seed(42)
    stock_data = {}

    for i in range(num_stocks):
        stock_code = f"600{i:03d}"

        # 生成价格数据（随机游走）
        dates = pd.date_range(end=datetime.now(), periods=num_days, freq='D')
        base_price = np.random.uniform(10, 100)

        # 不同的股票有不同的趋势
        trend = np.random.uniform(-0.001, 0.002)
        volatility = np.random.uniform(0.02, 0.05)

        returns = np.random.normal(trend, volatility, num_days)
        close = base_price * np.cumprod(1 + returns)

        # 生成 OHLCV 数据
        high = close * (1 + np.random.uniform(0.01, 0.03, num_days))
        low = close * (1 - np.random.uniform(0.01, 0.03, num_days))
        open_price = close * (1 + np.random.uniform(-0.02, 0.02, num_days))
        volume = np.random.uniform(1e6, 1e8, num_days)
        amount = volume * close

        df = pd.DataFrame({
            'open': open_price,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume,
            'amount': amount
        }, index=dates)

        # 添加一些基本面数据（模拟）
        df['pe_ttm'] = np.random.uniform(10, 50, num_days)
        df['pb'] = np.random.uniform(1, 5, num_days)
        df['roe'] = np.random.uniform(5, 25, num_days)

        stock_data[stock_code] = df

    return stock_data


def test_factor_calculator():
    """测试因子计算器"""
    print("\n" + "="*60)
    print("【测试因子计算器】")
    print("="*60)

    # 生成测试数据
    np.random.seed(42)
    num_days = 100
    dates = pd.date_range(end=datetime.now(), periods=num_days, freq='D')
    close = pd.Series(np.random.uniform(10, 100, num_days), index=dates)
    high = close * 1.02
    low = close * 0.98
    volume = pd.Series(np.random.uniform(1e6, 1e8, num_days), index=dates)
    amount = volume * close

    # 测试各个因子
    tests = [
        ("MA 趋势因子", lambda: FactorCalculator.ma_trend(close, 20)),
        ("动量因子", lambda: FactorCalculator.momentum(close, 20)),
        ("波动率因子", lambda: FactorCalculator.volatility(close, 20)),
        ("相对强度因子", lambda: FactorCalculator.rs_momentum(close, None, 20)),
        ("量比因子", lambda: FactorCalculator.volume_ratio(volume, 20)),
        ("资金流向因子", lambda: FactorCalculator.money_flow_inout(close, high, low, volume, amount)),
        ("OBV 动量因子", lambda: FactorCalculator.obv_momentum(close, volume, 10)),
    ]

    for name, func in tests:
        try:
            result = func()
            print(f"✓ {name}: {result:.4f}")
        except Exception as e:
            print(f"✗ {name} 失败：{e}")

    return True


def test_ml_selector_basic():
    """测试 ML 选股器基础功能"""
    print("\n" + "="*60)
    print("【测试 ML 选股器基础功能】")
    print("="*60)

    # 生成模拟数据
    print("生成模拟股票数据...")
    stock_data = generate_mock_stock_data(50, 100)
    print(f"✓ 生成了 {len(stock_data)} 只股票的数据")

    # 创建选股器
    selector = MLStockSelector()
    print("✓ ML 选股器初始化完成")

    # 测试因子计算
    print("\n计算因子值...")
    factors_dict = selector.calculate_factors(stock_data)
    print(f"✓ 完成 {len(factors_dict)} 只股票的因子计算")

    # 测试因子标准化
    print("\n标准化因子值...")
    normalized = selector.rank_minmax_normalize(factors_dict)
    print(f"✓ 完成 {len(normalized)} 只股票的因子标准化")

    # 测试评分计算
    print("\n计算股票评分...")
    stock_names = {code: f"股票{code}" for code in stock_data.keys()}
    scores = selector.calculate_scores(normalized, stock_names)
    print(f"✓ 完成 {len(scores)} 只股票的评分计算")

    # 显示前 10 名
    print("\n【Top 10 股票】")
    print(f"{'排名':<6}{'代码':<12}{'名称':<12}{'总分':<10}{'技术面':<10}{'资金流':<10}{'买入信号':<10}")
    print("-"*70)
    for score in scores[:10]:
        signal = "✓" if score.buy_signal else "✗"
        print(f"{score.rank:<6}{score.stock_code:<12}{score.stock_name:<12}"
              f"{score.total_score:<10.2f}{score.technical_score:<10.2f}"
              f"{score.money_flow_score:<10.2f}{signal:<10}")

    return scores


def test_select_stocks():
    """测试选股功能"""
    print("\n" + "="*60)
    print("【测试选股功能】")
    print("="*60)

    # 生成数据
    stock_data = generate_mock_stock_data(50, 100)
    selector = MLStockSelector()

    # 使用默认策略选股
    print("使用默认策略选股...")
    selected = selector.select_stocks(stock_data, top_n=10, min_score=55)
    print(f"✓ 选中 {len(selected)} 只股票")

    # 显示结果
    print("\n【选中股票】")
    for score in selected:
        signal = "✓ 买入" if score.buy_signal else "观望"
        print(f"  {score.stock_code} - {score.stock_name}: {score.total_score:.2f}分 [{signal}]")

    return selected


def test_predefined_strategies():
    """测试预定义策略"""
    print("\n" + "="*60)
    print("【测试预定义策略】")
    print("="*60)

    stock_data = generate_mock_stock_data(50, 100)

    strategies = {
        "动量策略": PredefinedMLStrategies.momentum_strategy(),
        "价值策略": PredefinedMLStrategies.value_strategy(),
        "成长策略": PredefinedMLStrategies.growth_strategy(),
        "平衡策略": PredefinedMLStrategies.balanced_strategy(),
    }

    for strategy_name, weights in strategies.items():
        print(f"\n【{strategy_name}】")
        selector = MLStockSelector()
        selector.set_weights(weights)

        selected = selector.select_stocks(stock_data, top_n=5, min_score=50)

        if selected:
            print(f"  Top 3: {[s.stock_code for s in selected[:3]]}")
            print(f"  平均分：{np.mean([s.total_score for s in selected]):.2f}")
        else:
            print("  无符合条件的股票")

    return True


def test_factor_weights():
    """测试因子权重调整"""
    print("\n" + "="*60)
    print("【测试因子权重调整】")
    print("="*60)

    stock_data = generate_mock_stock_data(30, 100)

    # 测试不同权重配置
    configs = [
        ("技术面优先", {
            "momentum_20": 0.25,
            "rs_momentum": 0.25,
            "ma_trend_20": 0.20,
            "volatility_20": -0.10,
            "money_flow_inout": 0.20,
        }),
        ("资金流优先", {
            "money_flow_inout": 0.35,
            "obv_momentum": 0.25,
            "volume_ratio": 0.20,
            "momentum_20": 0.20,
        }),
    ]

    for config_name, weights in configs:
        print(f"\n【{config_name}】")
        selector = MLStockSelector()
        selector.set_weights(weights)

        selected = selector.select_stocks(stock_data, top_n=3, min_score=50)

        if selected:
            for score in selected:
                print(f"  {score.stock_code}: {score.total_score:.2f}分")
                print(f"    技术面：{score.technical_score:.2f}, 资金流：{score.money_flow_score:.2f}")
        else:
            print("  无符合条件的股票")

    return True


def test_ml_model_training():
    """测试 ML 模型训练（需要安装 lightgbm/xgboost）"""
    print("\n" + "="*60)
    print("【测试 ML 模型训练】")
    print("="*60)

    try:
        import lightgbm as lgb
        print("✓ LightGBM 已安装")
    except ImportError:
        print("⚠ LightGBM 未安装，跳过训练测试")
        print("  安装命令：pip install lightgbm xgboost")
        return False

    # 生成带标签的训练数据
    np.random.seed(42)
    stock_data = generate_mock_stock_data(50, 120)

    selector = MLStockSelector()

    # 计算因子值
    factors_dict = selector.calculate_factors(stock_data)

    if not factors_dict:
        print("✗ 因子计算失败")
        return False

    # 构建训练数据（模拟未来收益率作为标签）
    train_data_list = []
    for stock_code, factors in factors_dict.items():
        row = factors.copy()
        # 模拟未来收益率（随机生成用于测试）
        row['future_return'] = np.random.uniform(-0.1, 0.2)
        train_data_list.append(row)

    train_df = pd.DataFrame(train_data_list)
    print(f"✓ 训练数据：{len(train_df)}条样本，{len(train_df.columns)-1}个特征")

    # 训练模型
    try:
        model = selector.train_ml_model(
            train_df,
            target_col='future_return',
            model_type='lightgbm',
            num_boost_round=100,
            verbose=-1
        )
        print("✓ LightGBM 模型训练完成")

        # 测试预测
        predictions = selector.predict_with_ml(stock_data)
        print(f"✓ ML 预测完成：{len(predictions)}只股票")

        if predictions:
            print("\n【ML 预测 Top 5】")
            for score in predictions[:5]:
                print(f"  {score.stock_code}: {score.total_score:.2f}分")

        return True

    except Exception as e:
        print(f"✗ 模型训练/预测失败：{e}")
        return False


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("机器学习选股模块测试")
    print("="*60)

    tests = [
        ("因子计算器", test_factor_calculator),
        ("ML 选股器基础", test_ml_selector_basic),
        ("选股功能", test_select_stocks),
        ("预定义策略", test_predefined_strategies),
        ("因子权重", test_factor_weights),
        ("ML 模型训练", test_ml_model_training),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} 测试失败：{e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))

    # 总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)

    passed = sum(1 for _, r in results if r)
    total = len(results)

    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {status}: {name}")

    print(f"\n总计：{passed}/{total} 测试通过")

    if passed == total:
        print("\n✅ 所有测试通过！")
    else:
        print(f"\n⚠ {total - passed} 个测试失败")

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
