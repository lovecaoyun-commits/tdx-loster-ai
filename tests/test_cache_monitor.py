"""
分布式缓存和实盘监控模块测试
"""

import sys
import os
import time
from datetime import datetime, timedelta

# 添加 src 到路径
script_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(script_dir, '..', 'src')
sys.path.insert(0, src_dir)

from distributed_cache import (
    DistributedCache, MemoryCache, CacheBackend,
    get_cache, reset_cache
)
from stock_monitor import (
    StockMonitor, AlertCondition, AlertType, AlertLevel,
    ConsoleNotifier, AlertPresets
)


def print_section(title: str) -> None:
    """打印章节标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_memory_cache() -> bool:
    """测试内存缓存"""
    print_section("测试 1: 内存缓存")

    cache = MemoryCache(max_size=100, default_ttl=60)

    # 测试设置和获取
    print("\n[1] 测试基本 SET/GET")
    cache.set('test', {'value': 123}, stock_code='000001', date='2026-03-22')
    result = cache.get('test', stock_code='000001', date='2026-03-22')
    assert result == {'value': 123}, f"期望 {{'value': 123}}, 得到 {result}"
    print(f"✓ SET/GET 测试通过：{result}")

    # 测试删除
    print("\n[2] 测试 DELETE")
    deleted = cache.delete('test', stock_code='000001', date='2026-03-22')
    assert deleted is True, "删除应该返回 True"
    result = cache.get('test', stock_code='000001', date='2026-03-22')
    assert result is None, "删除后应该返回 None"
    print("✓ DELETE 测试通过")

    # 测试统计
    print("\n[3] 测试统计")
    # 重新添加一些数据
    cache.set('stock', {'price': 10.5}, stock_code='000001')
    cache.set('stock', {'price': 20.3}, stock_code='000002')
    cache.set('stock', {'price': 15.8}, stock_code='000003')

    stats = cache.stats()
    print(f"缓存统计：{stats}")
    assert stats['size'] == 3, f"期望 size=3, 得到 {stats['size']}"
    print("✓ 统计测试通过")

    # 测试清空
    print("\n[4] 测试清空缓存")
    count = cache.clear()
    assert count == 3, f"期望删除 3 条，实际 {count}"
    stats = cache.stats()
    assert stats['size'] == 0, "清空后 size 应该为 0"
    print(f"✓ 清空缓存测试通过，删除了 {count} 条")

    print("\n✅ 内存缓存测试全部通过！")
    return True


def test_distributed_cache() -> bool:
    """测试分布式缓存"""
    print_section("测试 2: 分布式缓存管理器")

    # 测试内存后端
    print("\n[1] 测试内存后端")
    cache = DistributedCache(backend=CacheBackend.MEMORY, default_ttl=120)

    # 测试股票数据缓存方法
    stock_data = {'open': 10.5, 'high': 11.2, 'low': 10.3, 'close': 11.0}
    cache.set_stock_data('000001', '2026-03-20', '2026-03-22', stock_data)

    result = cache.get_stock_data('000001', '2026-03-20', '2026-03-22')
    assert result == stock_data, f"股票数据不匹配：{result}"
    print(f"✓ 股票数据缓存测试通过")

    # 测试因子数据缓存
    print("\n[2] 测试因子数据缓存")
    cache.set_factor_data('000001', '2026-03-22', 'ma_trend_5', 0.15)
    result = cache.get_factor_data('000001', '2026-03-22', 'ma_trend_5')
    assert result == 0.15, f"因子值不匹配：{result}"
    print(f"✓ 因子数据缓存测试通过")

    # 测试统计
    print("\n[3] 测试缓存统计")
    stats = cache.stats()
    print(f"缓存统计：{stats}")
    print("✓ 统计测试通过")

    print("\n✅ 分布式缓存管理器测试全部通过！")
    return True


def test_stock_monitor_basic() -> bool:
    """测试股票监控器基础功能"""
    print_section("测试 3: 股票监控器基础")

    monitor = StockMonitor()

    # 测试添加通知器
    print("\n[1] 测试添加通知器")
    notifier = ConsoleNotifier()
    monitor.add_notifier(notifier)
    stats = monitor.get_stats()
    assert stats['notifiers_count'] == 1, "通知器数量应该为 1"
    print("✓ 添加通知器测试通过")

    # 测试添加告警条件
    print("\n[2] 测试添加告警条件")
    condition = AlertCondition(
        stock_code='000001',
        alert_type=AlertType.PRICE_UP,
        threshold=15.0,
        level=AlertLevel.WARNING,
        description="测试价格上涨告警"
    )
    monitor.add_condition(condition)
    stats = monitor.get_stats()
    assert stats['conditions_count'] == 1, "条件数量应该为 1"
    print("✓ 添加告警条件测试通过")

    # 测试启用/禁用
    print("\n[3] 测试启用/禁用所有条件")
    monitor.disable_all_conditions()
    disabled_count = len([c for c in monitor._conditions if not c.enabled])
    assert disabled_count == 1, "应该有 1 个禁用条件"

    monitor.enable_all_conditions()
    enabled_count = len([c for c in monitor._conditions if c.enabled])
    assert enabled_count == 1, "应该有 1 个启用条件"
    print("✓ 启用/禁用测试通过")

    print("\n✅ 股票监控器基础测试全部通过！")
    return True


def test_alert_conditions() -> bool:
    """测试告警条件触发"""
    print_section("测试 4: 告警条件触发")

    monitor = StockMonitor()
    monitor.add_notifier(ConsoleNotifier())

    # 添加多种告警条件
    print("\n[1] 添加价格告警条件")
    monitor.add_condition(AlertCondition(
        stock_code='000001',
        alert_type=AlertType.PRICE_UP,
        threshold=15.0,
        level=AlertLevel.WARNING
    ))

    monitor.add_condition(AlertCondition(
        stock_code='000001',
        alert_type=AlertType.PRICE_DOWN,
        threshold=10.0,
        level=AlertLevel.CRITICAL
    ))

    # 测试价格上涨触发
    print("\n[2] 测试价格上涨触发")
    alerts = monitor.check_conditions(
        stock_code='000001',
        current_price=15.5,  # 超过 15.0 阈值
        volume=1000000
    )
    assert len(alerts) == 1, f"应该触发 1 个告警，实际 {len(alerts)}"
    assert alerts[0].alert_type == AlertType.PRICE_UP
    print(f"✓ 价格上涨告警触发：{alerts[0].message}")

    # 测试价格下跌触发
    print("\n[3] 测试价格下跌触发")
    alerts = monitor.check_conditions(
        stock_code='000001',
        current_price=9.8,  # 低于 10.0 阈值
        volume=1000000
    )
    assert len(alerts) == 1, f"应该触发 1 个告警，实际 {len(alerts)}"
    assert alerts[0].alert_type == AlertType.PRICE_DOWN
    assert alerts[0].level == AlertLevel.CRITICAL
    print(f"✓ 价格下跌告警触发：{alerts[0].message}")

    # 测试 RSI 超买
    print("\n[4] 测试 RSI 超买触发")
    monitor.add_condition(AlertCondition(
        stock_code='000002',
        alert_type=AlertType.RSI_OVERBOUGHT,
        threshold=70,
        level=AlertLevel.WARNING
    ))

    alerts = monitor.check_conditions(
        stock_code='000002',
        current_price=25.0,
        rsi=75.5  # 超过 70
    )
    assert len(alerts) == 1, f"应该触发 1 个告警，实际 {len(alerts)}"
    print(f"✓ RSI 超买告警触发：{alerts[0].message}")

    # 测试成交量异动
    print("\n[5] 测试成交量异动触发")
    monitor.add_condition(AlertCondition(
        stock_code='000003',
        alert_type=AlertType.VOLUME_SPIKE,
        threshold=3.0,  # 3 倍放量
        level=AlertLevel.WARNING
    ))

    alerts = monitor.check_conditions(
        stock_code='000003',
        current_price=30.0,
        volume=3000000,  # 3 倍于平均
        avg_volume=1000000
    )
    assert len(alerts) == 1, f"应该触发 1 个告警，实际 {len(alerts)}"
    print(f"✓ 成交量异动告警触发：{alerts[0].message}")

    print("\n✅ 告警条件触发测试全部通过！")
    return True


def test_alert_presets() -> bool:
    """测试预定义告警条件"""
    print_section("测试 5: 预定义告警条件")

    # 测试突破告警
    print("\n[1] 测试突破告警预设")
    conditions = AlertPresets.price_breakout(
        stock_code='000001',
        resistance=20.0,
        support=15.0,
        level=AlertLevel.CRITICAL
    )
    assert len(conditions) == 2, "应该有 2 个条件"
    assert conditions[0].alert_type == AlertType.BREAK_RESISTANCE
    assert conditions[0].threshold == 20.0
    assert conditions[1].alert_type == AlertType.BREAK_SUPPORT
    assert conditions[1].threshold == 15.0
    print("✓ 突破告警预设测试通过")

    # 测试 RSI 极值告警
    print("\n[2] 测试 RSI 极值告警预设")
    conditions = AlertPresets.rsi_extreme(
        stock_code='000002',
        overbought=75,
        oversold=25,
        level=AlertLevel.WARNING
    )
    assert len(conditions) == 2, "应该有 2 个条件"
    assert conditions[0].threshold == 75
    assert conditions[1].threshold == 25
    print("✓ RSI 极值告警预设测试通过")

    # 测试成交量异动告警
    print("\n[3] 测试成交量异动告警预设")
    condition = AlertPresets.volume_spike_alert(
        stock_code='000003',
        multiplier=5.0,
        level=AlertLevel.CRITICAL
    )
    assert condition.alert_type == AlertType.VOLUME_SPIKE
    assert condition.threshold == 5.0
    print("✓ 成交量异动告警预设测试通过")

    print("\n✅ 预定义告警条件测试全部通过！")
    return True


def test_monitor_stats() -> bool:
    """测试监控统计"""
    print_section("测试 6: 监控统计")

    monitor = StockMonitor()

    # 添加一些条件
    monitor.add_condition(AlertCondition(
        stock_code='000001',
        alert_type=AlertType.PRICE_UP,
        threshold=15.0
    ))
    monitor.add_condition(AlertCondition(
        stock_code='000002',
        alert_type=AlertType.RSI_OVERBOUGHT,
        threshold=70
    ))

    # 添加通知器
    monitor.add_notifier(ConsoleNotifier())

    # 获取统计
    print("\n[1] 获取监控统计")
    stats = monitor.get_stats()
    print(f"监控统计：{stats}")

    assert stats['conditions_count'] == 2, f"期望 2 个条件，得到 {stats['conditions_count']}"
    assert stats['enabled_conditions'] == 2, "期望 2 个启用条件"
    assert stats['notifiers_count'] == 1, "期望 1 个通知器"
    assert stats['monitoring'] is False, "监控应该未启动"

    print("✓ 监控统计测试通过")

    print("\n✅ 监控统计测试全部通过！")
    return True


def run_all_tests() -> None:
    """运行所有测试"""
    print("=" * 60)
    print("  分布式缓存和实盘监控模块测试")
    print("=" * 60)

    tests = [
        ("内存缓存", test_memory_cache),
        ("分布式缓存管理器", test_distributed_cache),
        ("股票监控器基础", test_stock_monitor_basic),
        ("告警条件触发", test_alert_conditions),
        ("预定义告警条件", test_alert_presets),
        ("监控统计", test_monitor_stats),
    ]

    results = []

    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result, None))
        except Exception as e:
            results.append((name, False, str(e)))
            print(f"\n❌ {name} 测试失败：{e}")
            import traceback
            traceback.print_exc()

    # 打印总结
    print_section("测试总结")

    passed = sum(1 for _, result, _ in results if result)
    total = len(results)

    for name, result, error in results:
        status = "✓ 通过" if result else f"✗ 失败 ({error})"
        print(f"  {status}: {name}")

    print(f"\n总计：{passed}/{total} 测试通过")

    if passed == total:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败")


if __name__ == '__main__':
    run_all_tests()
