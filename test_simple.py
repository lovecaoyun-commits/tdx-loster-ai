#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
简化版测试脚本 - 测试模块导入和基本功能
"""

import sys
import time
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, 'C:/Users/CaoYun/lobsterai/project/tdx-loster-ai')

def test_redis_cache_module():
    """测试 Redis 缓存模块"""
    print("\n" + "="*60)
    print("📦 测试 Redis 缓存模块")
    print("="*60)

    try:
        # 测试模块导入
        from src.redis_cache import RedisCache, RedisCacheConfig

        print("\n✅ RedisCache 模块导入成功")
        print("✅ RedisCacheConfig 模块导入成功")

        # 创建配置
        config = RedisCacheConfig({
            "host": "localhost",
            "port": 6379,
            "db": 0,
            "quote_ttl": 30,
            "kline_ttl": 60
        })

        print(f"\n配置信息:")
        print(f"   - Redis 地址：{config.host}:{config.port}")
        print(f"   - 行情 TTL: {config.quote_ttl}秒")
        print(f"   - K 线 TTL: {config.kline_ttl}秒")

        # 创建缓存实例
        cache = RedisCache(config)
        print(f"\n✅ RedisCache 实例创建成功")

        # 测试连接
        print(f"\n尝试连接 Redis...")
        connected = cache.connect()

        if connected:
            print(f"✅ Redis 连接成功")
            print(f"   → Redis 服务已运行，缓存功能可用")
        else:
            print(f"⚠️  Redis 未运行，使用内存缓存模式")
            print(f"   → 安装 Redis 后功能更佳")

        return True

    except ImportError as e:
        print(f"\n❌ 模块导入失败：{e}")
        return False
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


def test_stock_screener_module():
    """测试条件选股模块"""
    print("\n" + "="*60)
    print("📈 测试条件选股模块")
    print("="*60)

    try:
        # 测试模块导入
        from src.stock_screener import (
            StockScreener, StockCondition, StockResult,
            ConditionType, IndicatorType, TechnicalIndicators
        )

        print("\n✅ StockScreener 模块导入成功")
        print("✅ StockCondition 模块导入成功")
        print("✅ StockResult 模块导入成功")
        print("✅ ConditionType 模块导入成功")
        print("✅ IndicatorType 模块导入成功")
        print("✅ TechnicalIndicators 模块导入成功")

        # 测试条件类型
        print(f"\n支持的条件类型:")
        for ct in ConditionType:
            print(f"   - {ct.name}: {ct.value}")

        # 测试指标类型
        print(f"\n支持的指标类型:")
        for it in IndicatorType:
            print(f"   - {it.name}: {it.value}")

        # 创建选股器
        screener = StockScreener()
        print(f"\n✅ StockScreener 实例创建成功")

        # 测试设置股票池
        test_stocks = ['600519.SH', '000858.SZ', '002415.SZ']
        screener.set_stock_pool(test_stocks)
        print(f"\n✅ 设置股票池：{test_stocks}")

        # 显示可用方法
        print(f"\nStockScreener 主要方法:")
        print(f"   - set_stock_pool(): 设置股票池")
        print(f"   - add_condition(): 添加选股条件")
        print(f"   - screen(): 执行选股")
        print(f"   - clear_conditions(): 清空条件")

        # 测试条件创建
        print(f"\n测试条件创建:")

        # 价格大于条件
        cond1 = StockCondition(
            indicator=IndicatorType.PRICE,
            condition=ConditionType.GREATER,
            value=100.0
        )
        print(f"   ✅ 创建条件：价格 {cond1.condition.value} {cond1.value}")
        screener.add_condition(cond1)

        # 上穿条件
        cond2 = StockCondition(
            indicator=IndicatorType.MA,
            condition=ConditionType.CROSS_ABOVE,
            value=20,
            period=5
        )
        print(f"   ✅ 创建条件：MA 上穿 {cond2.value}")
        screener.add_condition(cond2)

        print(f"\n✅ 已添加 {len(screener.conditions)} 个选股条件")

        # 测试选股（模拟）
        print(f"\n✅ 条件选股功能测试完成")
        print(f"   提示：完整选股需要通达信数据源支持")

        return True

    except ImportError as e:
        print(f"\n❌ 模块导入失败：{e}")
        print(f"   提示：需要安装 numpy 和 pandas")
        return False
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    print("\n" + "🚀"*30)
    print("   通达信 - LOSter AI 新功能测试")
    print("🚀"*30)
    print(f"\n测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {
        'redis_cache': False,
        'stock_screener': False
    }

    # 测试 Redis 缓存
    print("\n" + "="*60)
    print("测试 1/2: Redis 缓存功能")
    print("="*60)
    results['redis_cache'] = test_redis_cache_module()

    # 测试条件选股
    print("\n" + "="*60)
    print("测试 2/2: 条件选股功能")
    print("="*60)
    results['stock_screener'] = test_stock_screener_module()

    # 输出测试报告
    print("\n" + "="*60)
    print("📊 测试报告")
    print("="*60)
    print(f"Redis 缓存模块：     {'✅ 通过' if results['redis_cache'] else '❌ 失败'}")
    print(f"条件选股模块：     {'✅ 通过' if results['stock_screener'] else '❌ 失败'}")

    # 总结
    print("\n" + "="*60)
    if results['redis_cache'] and results['stock_screener']:
        print("🎉 所有模块测试通过！")
        print("\n📝 下一步建议:")
        print("   1. 启动 Agent 服务：python -m src.agent_server")
        print("   2. 访问 Swagger 文档：http://localhost:8000/docs")
        print("   3. 测试 API 接口:")
        print("      - GET  /api/cache/stats (缓存统计)")
        print("      - POST /api/screen (条件选股)")
        print("      - GET  /api/screen/strategies (策略列表)")
    else:
        print("\n⚠️  部分测试未通过，请检查:")
        if not results['redis_cache']:
            print("   - Redis 缓存：检查 redis-py 库是否正确安装")
        if not results['stock_screener']:
            print("   - 条件选股：安装依赖 pip install numpy pandas")

    print("\n" + "="*60)


if __name__ == '__main__':
    main()
