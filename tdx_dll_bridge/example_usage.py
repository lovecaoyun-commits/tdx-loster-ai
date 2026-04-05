#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
TDX Bridge 使用示例
展示如何使用通达信 AI 桥接器
"""

import sys
import os

# 添加当前目录到 Python 路径
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

from tdx_bridge import TDXBridge, StockResult, AlertInfo
import json


def example_basic_usage():
    """基础使用示例"""
    print("\n" + "="*60)
    print("📚 TDX Bridge 基础使用示例")
    print("="*60)

    # 1. 创建桥接器实例
    bridge = TDXBridge()

    # 2. 初始化
    result = bridge.initialize()
    print(f"\n✅ 初始化结果：{'成功' if result == 0 else '失败'}")

    # 3. 检查状态
    status = json.loads(bridge.get_health_status())
    print(f"📊 系统状态：{status['status']}")
    print(f"📦 版本：{status['version']}")

    # 4. 执行 AI 选股
    print("\n" + "-"*60)
    print("🔍 执行 AI 选股 (平衡策略)...")
    print("-"*60)

    results = []
    count = bridge.run_stock_screener(
        strategy=3,  # 平衡策略
        stock_pool="",  # 默认股票池
        max_results=10,
        results=results
    )

    if count > 0:
        print(f"\n✅ 选出 {count} 只股票:\n")
        for r in results:
            print(f"  {r.rank}. {r.code} - {r.name}")
            print(f"     综合评分：{r.score}")
            print(f"     技术={r.tech_score:.1f} 基本={r.fund_score:.1f} "
                  f"资金={r.flow_score:.1f} 情绪={r.sentiment_score:.1f}")
            print()

    # 5. 获取股票分析
    print("-"*60)
    print("📈 获取股票分析...")
    print("-"*60)

    report = json.loads(bridge.get_stock_analysis("300750.SZ"))
    print(f"\n股票代码：{report.get('code')}")
    analysis = report.get('analysis', {})
    print(f"摘要：{analysis.get('summary')}")
    print(f"技术面：{analysis.get('tech_analysis')}")
    print(f"基本面：{analysis.get('fund_analysis')}")
    print(f"建议：{analysis.get('recommendation')}")

    # 6. 设置告警
    print("\n" + "-"*60)
    print("🔔 设置股价告警...")
    print("-"*60)

    alert_id = bridge.set_alert(
        stock_code="300750.SZ",
        condition="price > 300",
        alert_type=1,  # 价格告警
        alert_level=3
    )
    print(f"✅ 告警设置成功，ID={alert_id}")

    # 7. 查看告警列表
    alerts = json.loads(bridge.get_alerts())
    print(f"\n📋 当前告警数量：{len(alerts)}")
    for alert in alerts:
        print(f"  - ID={alert['id']}, 股票={alert['stock_code']}, "
              f"条件={alert['condition']}, 级别={alert['alert_level']}")

    # 8. 缓存统计
    print("\n" + "-"*60)
    print("💾 缓存统计...")
    print("-"*60)

    cache_stats = json.loads(bridge.get_cache_stats())
    print(f"缓存大小：{cache_stats['size']} 条目")
    print(f"命中率：{cache_stats['hit_rate']:.2%}")
    print(f"后端：{cache_stats['backend']}")

    # 9. 关闭桥接器
    bridge.shutdown()
    print("\n✅ 桥接器已关闭")


def example_alert_callback():
    """告警回调示例"""
    print("\n" + "="*60)
    print("🔔 TDX Bridge 告警回调示例")
    print("="*60)

    def on_alert_triggered(alert: AlertInfo):
        print(f"\n⚠️ 告警触发！")
        print(f"   股票：{alert.stock_code}")
        print(f"   条件：{alert.condition}")
        print(f"   级别：{alert.alert_level}")
        print(f"   时间：{alert.trigger_time}")

    bridge = TDXBridge()
    bridge.initialize()

    # 设置告警回调
    bridge.set_alert_callback(on_alert_triggered)

    # 添加测试告警
    bridge.set_alert("300750.SZ", "price > 250", alert_level=2)

    # 模拟股票数据并检查告警
    test_data = {
        "code": "300750.SZ",
        "price": 260.0,
        "change_percent": 3.5
    }

    print("\n📊 模拟股票数据检查...")
    triggered = bridge.check_alerts(test_data)

    if triggered:
        print(f"✅ 触发 {len(triggered)} 个告警")
    else:
        print("⏸️ 无告警触发")

    bridge.shutdown()


def example_multi_strategy():
    """多策略对比示例"""
    print("\n" + "="*60)
    print("📊 TDX Bridge 多策略对比示例")
    print("="*60)

    bridge = TDXBridge()
    bridge.initialize()

    strategies = {
        0: "动量策略",
        1: "价值策略",
        2: "成长策略",
        3: "平衡策略"
    }

    all_results = {}

    for strat_id, strat_name in strategies.items():
        results = []
        bridge.run_stock_screener(
            strategy=strat_id,
            max_results=3,
            results=results
        )
        all_results[strat_name] = results

    # 展示对比
    for strat_name, results in all_results.items():
        print(f"\n📈 {strat_name}:")
        for r in results:
            print(f"   {r.rank}. {r.code} - {r.name} ({r.score}分)")

    bridge.shutdown()


def example_log_callback():
    """日志回调示例"""
    print("\n" + "="*60)
    print("📝 TDX Bridge 日志回调示例")
    print("="*60)

    def on_log(level: int, message: str):
        level_map = {1: "❌", 2: "ℹ️", 3: "⚙️"}
        icon = level_map.get(level, "📄")
        print(f"{icon} [{level}] {message}")

    bridge = TDXBridge()
    bridge.set_log_callback(on_log)
    bridge.initialize()

    bridge.run_stock_screener(strategy=3, max_results=5)
    bridge.set_alert("002594.SZ", "change > 5%", alert_level=2)

    bridge.shutdown()


if __name__ == "__main__":
    import sys

    examples = {
        "basic": example_basic_usage,
        "alert": example_alert_callback,
        "multi": example_multi_strategy,
        "log": example_log_callback
    }

    if len(sys.argv) > 1:
        example_name = sys.argv[1]
        if example_name in examples:
            examples[example_name]()
        else:
            print(f"未知示例：{example_name}")
            print("可用示例：basic, alert, multi, log")
    else:
        # 默认运行基础示例
        example_basic_usage()

        # 询问是否运行其他示例
        print("\n" + "="*60)
        print("其他示例：")
        print("  python example_usage.py alert  - 告警回调示例")
        print("  python example_usage.py multi  - 多策略对比")
        print("  python example_usage.py log    - 日志回调示例")
        print("="*60)
