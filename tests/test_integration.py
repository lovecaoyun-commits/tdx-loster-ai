"""
集成测试脚本
测试完整的智能选股和监控流程
"""

import sys
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List
import random

# 添加 src 到路径
script_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(script_dir, '..', 'src')
sys.path.insert(0, src_dir)

from ml_stock_selector import MLStockSelector, PredefinedMLStrategies, FactorCategory
from distributed_cache import DistributedCache, CacheBackend, get_cache
from stock_monitor import (
    StockMonitor, AlertCondition, AlertType, AlertLevel,
    ConsoleNotifier, AlertPresets
)


def generate_mock_stock_data(stock_codes: List[str],
                              days: int = 60) -> Dict[str, Any]:
    """
    生成模拟股票数据

    Args:
        stock_codes: 股票代码列表
        days: 天数

    Returns:
        股票数据字典
    """
    stock_data = {}

    for code in stock_codes:
        data = {
            'code': code,
            'name': f"股票{code}",
            'daily_data': [],
            'fundamentals': {
                'pe_ttm': random.uniform(10, 50),
                'pb': random.uniform(1, 5),
                'roe': random.uniform(5, 25),
                'revenue_growth': random.uniform(-10, 50),
                'net_profit_growth': random.uniform(-20, 100)
            }
        }

        base_price = random.uniform(10, 50)

        for i in range(days):
            date = (datetime.now() - timedelta(days=days - i)).strftime('%Y-%m-%d')

            # 随机生成价格
            change_pct = random.uniform(-0.05, 0.05)
            close = base_price * (1 + change_pct)
            open_price = close * random.uniform(0.98, 1.02)
            high = max(open_price, close) * random.uniform(1.0, 1.03)
            low = min(open_price, close) * random.uniform(0.97, 1.0)
            volume = random.randint(100000, 10000000)

            data['daily_data'].append({
                'date': date,
                'open': round(open_price, 2),
                'high': round(high, 2),
                'low': round(low, 2),
                'close': round(close, 2),
                'volume': volume,
                'amount': volume * close  # 成交额
            })

            # 添加基本面数据到 daily_data（用于因子计算）
            data['daily_data'][-1]['pe_ttm'] = data['fundamentals']['pe_ttm']
            data['daily_data'][-1]['pb'] = data['fundamentals']['pb']
            data['daily_data'][-1]['roe'] = data['fundamentals']['roe']

            base_price = close

        stock_data[code] = data

    return stock_data


def test_integrated_workflow() -> bool:
    """测试完整的工作流程"""
    print("\n" + "=" * 70)
    print("  集成测试：智能选股 + 缓存 + 监控")
    print("=" * 70)

    # ==================== 步骤 1: 初始化组件 ====================
    print("\n【步骤 1】初始化组件...")

    # 初始化缓存
    cache = DistributedCache(backend=CacheBackend.MEMORY, default_ttl=300)
    print(f"  ✓ 缓存初始化完成，后端：{cache.backend.value}")

    # 初始化选股器
    selector = MLStockSelector()
    print("  ✓ 选股器初始化完成")

    # 初始化监控器
    monitor = StockMonitor()
    monitor.add_notifier(ConsoleNotifier())
    print("  ✓ 监控器初始化完成")

    # ==================== 步骤 2: 生成模拟数据 ====================
    print("\n【步骤 2】生成模拟股票数据...")

    stock_codes = ['000001', '000002', '000003', '000004', '000005']
    stock_data = generate_mock_stock_data(stock_codes, days=60)
    print(f"  ✓ 生成 {len(stock_codes)} 只股票，60 天数据")

    # ==================== 步骤 3: 缓存数据 ====================
    print("\n【步骤 3】缓存股票数据...")

    for code in stock_codes:
        data = stock_data[code]
        cache.set_stock_data(
            code,
            (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d'),
            datetime.now().strftime('%Y-%m-%d'),
            data
        )

    print(f"  ✓ 已缓存 {len(stock_codes)} 只股票数据")

    # 测试缓存命中
    cached_stats = cache.stats()
    print(f"  ✓ 缓存统计：size={cached_stats['size']}, hit_rate={cached_stats.get('hit_rate', 'N/A')}")

    # ==================== 步骤 4: 计算因子 ====================
    print("\n【步骤 4】计算技术面因子...")

    for code in stock_codes:
        data = stock_data[code]
        selector.calculate_factors(data)
        print(f"  ✓ {code}: 因子计算完成")

    # ==================== 步骤 5: 综合评分选股 ====================
    print("\n【步骤 5】综合评分选股...")

    # 使用平衡策略
    weights = PredefinedMLStrategies.balanced_strategy()
    selector.set_weights(weights)
    print(f"  ✓ 设置权重策略：共 {len(weights)} 个因子权重")

    # 选股
    selected = selector.select_stocks(stock_data, top_n=3, min_score=50)
    print(f"  ✓ 选出 {len(selected)} 只股票")

    if selected:
        print("\n  选股结果：")
        print("  " + "-" * 60)
        print(f"  {'排名':<6} {'代码':<10} {'名称':<10} {'总分':<8} {'技术面':<8} {'基本面':<8} {'资金流':<8}")
        print("  " + "-" * 60)

        for i, score in enumerate(selected, 1):
            print(f"  {i:<6} {score.stock_code:<10} {score.stock_name:<10} "
                  f"{score.total_score:<8.2f} {score.technical_score:<8.2f} "
                  f"{score.fundamental_score:<8.2f} {score.money_flow_score:<8.2f}")

        print("  " + "-" * 60)

    # ==================== 步骤 6: 设置监控告警 ====================
    print("\n【步骤 6】设置监控告警...")

    if selected:
        # 为选中的股票设置告警
        for score in selected:
            code = score.stock_code
            current_price = stock_data[code]['daily_data'][-1]['close']

            # 设置突破告警
            resistance = current_price * 1.05  # 阻力位：当前价的 105%
            support = current_price * 0.95     # 支撑位：当前价的 95%

            conditions = AlertPresets.price_breakout(
                stock_code=code,
                resistance=resistance,
                support=support,
                level=AlertLevel.WARNING
            )

            for cond in conditions:
                monitor.add_condition(cond)

            print(f"  ✓ {code}: 设置突破告警 (阻力={resistance:.2f}, 支撑={support:.2f})")

            # 设置 RSI 极值告警
            rsi_conditions = AlertPresets.rsi_extreme(
                stock_code=code,
                overbought=70,
                oversold=30,
                level=AlertLevel.WARNING
            )

            for cond in rsi_conditions:
                monitor.add_condition(cond)

            print(f"  ✓ {code}: 设置 RSI 极值告警")

    # ==================== 步骤 7: 模拟价格变动触发告警 ====================
    print("\n【步骤 7】模拟价格变动触发告警...")

    if selected:
        for score in selected[:1]:  # 只测试第一只股票
            code = score.stock_code
            current_price = stock_data[code]['daily_data'][-1]['close']

            # 模拟价格上涨突破阻力位
            print(f"\n  模拟 {code} 价格上涨...")
            alerts = monitor.check_conditions(
                stock_code=code,
                current_price=current_price * 1.06,  # 上涨 6%
                volume=5000000,
                rsi=65
            )
            print(f"  ✓ 触发 {len(alerts)} 个告警")

    # ==================== 步骤 8: 获取统计信息 ====================
    print("\n【步骤 8】获取系统统计...")

    monitor_stats = monitor.get_stats()
    print(f"  监控统计:")
    print(f"    - 告警条件数：{monitor_stats['conditions_count']}")
    print(f"    - 启用条件数：{monitor_stats['enabled_conditions']}")
    print(f"    - 历史告警数：{len(monitor.get_alerts_history())}")
    print(f"    - 通知器数：{monitor_stats['notifiers_count']}")

    cache_stats = cache.stats()
    print(f"  缓存统计:")
    print(f"    - 缓存条目：{cache_stats['size']}")
    print(f"    - 命中率：{cache_stats.get('hit_rate', 'N/A')}")

    # ==================== 测试完成 ====================
    print("\n" + "=" * 70)
    print("  集成测试完成！")
    print("=" * 70)

    return True


def main():
    """主函数"""
    print("\n" + "=" * 70)
    print("  智能选股系统 - 集成测试")
    print("=" * 70)

    try:
        success = test_integrated_workflow()

        if success:
            print("\n✅ 集成测试通过！")
            return 0
        else:
            print("\n❌ 集成测试失败！")
            return 1

    except Exception as e:
        print(f"\n❌ 集成测试出错：{e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())
