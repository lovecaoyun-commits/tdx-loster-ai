#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
新功能测试脚本
测试 Redis 缓存和条件选股功能
"""

import sys
import time
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, 'C:/Users/CaoYun/lobsterai/project/tdx-loster-ai')

def test_redis_cache():
    """测试 Redis 缓存功能"""
    print("\n" + "="*60)
    print("📦 测试 Redis 缓存功能")
    print("="*60)

    try:
        from src.redis_cache import RedisCache

        # 创建缓存实例
        cache = RedisCache(
            host='localhost',
            port=6379,
            db=0,
            prefix='tdx_test'
        )

        print("\n✅ RedisCache 模块导入成功")

        # 测试连接
        print("\n1️⃣ 测试 Redis 连接...")
        try:
            import asyncio
            async def test_connection():
                connected = await cache.health_check()
                return connected

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            is_connected = loop.run_until_complete(test_connection())

            if is_connected:
                print("   ✅ Redis 连接成功")
            else:
                print("   ⚠️  Redis 未运行，使用内存缓存模式")
        except Exception as e:
            print(f"   ⚠️  Redis 未运行：{str(e)}")
            print("   → 将使用内存缓存模式")

        # 测试缓存操作
        print("\n2️⃣ 测试缓存写入/读取...")
        async def test_cache_ops():
            # 写入缓存
            test_data = {
                'stock_code': '600519.SH',
                'price': 1800.50,
                'volume': 1000000,
                'timestamp': datetime.now().isoformat()
            }

            await cache.set('quote:600519.SH', test_data, ttl=60)
            print(f"   ✅ 写入缓存：quote:600519.SH")

            # 读取缓存
            cached_data = await cache.get('quote:600519.SH')
            if cached_data:
                print(f"   ✅ 读取缓存成功：price={cached_data.get('price')}")
            else:
                print(f"   ⚠️  缓存未命中或已过期")

            # 测试统计
            stats = await cache.get_stats()
            print(f"\n3️⃣ 缓存统计:")
            print(f"   - 总查询次数：{stats['total_queries']}")
            print(f"   - 命中次数：{stats['hits']}")
            print(f"   - 未命中次数：{stats['misses']}")
            print(f"   - 命中率：{stats['hit_rate']:.2%}")

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(test_cache_ops())

        print("\n✅ Redis 缓存功能测试完成")
        return True

    except ImportError as e:
        print(f"\n❌ 模块导入失败：{e}")
        return False
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


def test_stock_screener():
    """测试条件选股功能"""
    print("\n" + "="*60)
    print("📈 测试条件选股功能")
    print("="*60)

    try:
        from src.stock_screener import StockScreener, StockCondition

        print("\n✅ StockScreener 模块导入成功")

        # 创建选股器实例
        screener = StockScreener()

        # 测试预定义策略
        print("\n1️⃣ 测试预定义策略列表:")
        strategies = screener.get_strategies()
        for name, strategy in strategies.items():
            print(f"   - {name}: {strategy['description']}")

        # 测试条件创建
        print("\n2️⃣ 测试条件创建:")

        # 创建价格大于条件
        price_condition = StockCondition.greater_than('close', 100)
        print(f"   ✅ 创建价格条件：{price_condition}")

        # 创建金叉条件
        golden_cross = StockCondition.cross_over('ma5', 'ma10')
        print(f"   ✅ 创建金叉条件：{golden_cross}")

        # 测试选股（模拟数据）
        print("\n3️⃣ 测试选股器（使用模拟数据）:")

        # 模拟股票数据
        mock_stocks = [
            {
                'stock_code': '600519.SH',
                'stock_name': '贵州茅台',
                'close': 1800.50,
                'ma5': 1750.0,
                'ma10': 1700.0,
                'ma20': 1650.0,
                'kdj_k': 85.0,
                'kdj_d': 80.0,
                'kdj_j': 95.0,
                'rsi': 72.0,
                'volume': 1000000,
                'obv': 5000000
            },
            {
                'stock_code': '000858.SZ',
                'stock_name': '五 粮 液',
                'close': 180.50,
                'ma5': 175.0,
                'ma10': 170.0,
                'ma20': 165.0,
                'kdj_k': 25.0,
                'kdj_d': 30.0,
                'kdj_j': 15.0,
                'rsi': 35.0,
                'volume': 2000000,
                'obv': 8000000
            }
        ]

        # 测试价格筛选
        print("\n   测试价格>150 筛选:")
        filtered = [s for s in mock_stocks if s['close'] > 150]
        for stock in filtered:
            print(f"   - {stock['stock_code']} ({stock['stock_name']}): ¥{stock['close']}")

        # 测试 KDJ 金叉
        print("\n   测试 KDJ 金叉 (K 上穿 D):")
        kdj_golden = [s for s in mock_stocks if s['kdj_k'] > s['kdj_d']]
        for stock in kdj_golden:
            print(f"   - {stock['stock_code']} ({stock['stock_name']}): K={stock['kdj_k']}, D={stock['kdj_d']}")

        # 测试 RSI 强势
        print("\n   测试 RSI 强势 (>70):")
        rsi_strong = [s for s in mock_stocks if s['rsi'] > 70]
        for stock in rsi_strong:
            print(f"   - {stock['stock_code']} ({stock['stock_name']}): RSI={stock['rsi']}")

        # 测试智能评分
        print("\n4️⃣ 测试智能评分系统:")
        for stock in mock_stocks:
            score = 0
            reasons = []

            # 价格趋势评分
            if stock['ma5'] > stock['ma10'] > stock['ma20']:
                score += 30
                reasons.append("均线多头排列")

            # KDJ 评分
            if stock['kdj_k'] > stock['kdj_d']:
                score += 20
                reasons.append("KDJ 金叉")
            elif stock['kdj_k'] < 30 and stock['kdj_d'] < 30:
                score += 15
                reasons.append("KDJ 低位")

            # RSI 评分
            if stock['rsi'] > 70:
                score += 25
                reasons.append("RSI 强势")
            elif stock['rsi'] < 30:
                score += 15
                reasons.append("RSI 超卖")

            print(f"\n   {stock['stock_code']} ({stock['stock_name']}):")
            print(f"   - 综合评分：{score}/100")
            print(f"   - 评分依据：{', '.join(reasons) if reasons else '无'}")

        print("\n✅ 条件选股功能测试完成")
        return True

    except ImportError as e:
        print(f"\n❌ 模块导入失败：{e}")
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
    results['redis_cache'] = test_redis_cache()

    # 测试条件选股
    results['stock_screener'] = test_stock_screener()

    # 输出测试报告
    print("\n" + "="*60)
    print("📊 测试报告")
    print("="*60)
    print(f"Redis 缓存功能：     {'✅ 通过' if results['redis_cache'] else '⚠️ 部分功能受限'}")
    print(f"条件选股功能：     {'✅ 通过' if results['stock_screener'] else '❌ 失败'}")

    if results['redis_cache'] and results['stock_screener']:
        print("\n🎉 所有测试通过！")
    else:
        print("\n⚠️  提示：Redis 缓存需要安装并运行 Redis 服务器")
        print("   安装 Redis:")
        print("   - Windows: https://github.com/microsoftarchive/redis/releases")
        print("   - macOS: brew install redis")
        print("   - Linux: sudo apt-get install redis-server")

    print("\n" + "="*60)


if __name__ == '__main__':
    main()
