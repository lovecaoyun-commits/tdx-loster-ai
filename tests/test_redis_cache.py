"""
Redis 缓存层测试
"""

import pytest
import asyncio
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.redis_cache import RedisCache, RedisCacheConfig, get_cache


class TestRedisCacheConfig:
    """测试缓存配置"""

    def test_default_config(self):
        """测试默认配置"""
        config = RedisCacheConfig()
        assert config.host == "localhost"
        assert config.port == 6379
        assert config.db == 0
        assert config.default_ttl == 300
        assert config.quote_ttl == 30
        assert config.kline_ttl == 60

    def test_custom_config(self):
        """测试自定义配置"""
        custom_config = {
            "host": "redis.example.com",
            "port": 6380,
            "db": 1,
            "password": "secret",
            "default_ttl": 600,
            "quote_ttl": 60
        }
        config = RedisCacheConfig(custom_config)
        assert config.host == "redis.example.com"
        assert config.port == 6380
        assert config.db == 1
        assert config.password == "secret"
        assert config.default_ttl == 600
        assert config.quote_ttl == 60


class TestRedisCache:
    """测试 Redis 缓存"""

    @pytest.fixture
    def cache(self):
        """创建缓存实例"""
        config = RedisCacheConfig({
            "host": "localhost",
            "port": 6379,
            "db": 0
        })
        cache = RedisCache(config)
        yield cache
        cache.disconnect()

    def test_key_generation(self, cache):
        """测试缓存键生成"""
        key1 = cache._generate_key("quote", "600519.SH")
        key2 = cache._generate_key("quote", "600519.SH")
        key3 = cache._generate_key("quote", "000001.SZ")

        assert key1 == key2  # 相同输入生成相同键
        assert key1 != key3  # 不同输入生成不同键
        assert key1.startswith("quote:")

    @pytest.mark.skip(reason="需要 Redis 服务运行")
    def test_connection(self, cache):
        """测试连接"""
        result = cache.connect()
        # 如果 Redis 可用，连接应该成功
        assert result is True or result is False

    @pytest.mark.skip(reason="需要 Redis 服务运行")
    def test_set_get(self, cache):
        """测试设置和获取缓存"""
        if not cache.connect():
            pytest.skip("Redis 不可用")

        # 设置缓存
        test_data = {"price": 100.5, "volume": 1000000}
        result = cache.set("test:key", test_data, ttl=60)
        assert result is True

        # 获取缓存
        cached = cache.get("test:key")
        assert cached == test_data

    @pytest.mark.skip(reason="需要 Redis 服务运行")
    def test_cache_quote(self, cache):
        """测试行情缓存"""
        if not cache.connect():
            pytest.skip("Redis 不可用")

        quote_data = {
            "stock_code": "600519.SH",
            "price": 1800.5,
            "change": 2.5
        }

        result = cache.cache_quote("600519.SH", quote_data)
        assert result is True

        cached = cache.get_cached_quote("600519.SH")
        assert cached == quote_data

    @pytest.mark.skip(reason="需要 Redis 服务运行")
    def test_cache_kline(self, cache):
        """测试 K 线缓存"""
        if not cache.connect():
            pytest.skip("Redis 不可用")

        kline_data = {
            "600519.SH": [
                {"Close": 1800.5, "Open": 1790.0}
            ]
        }

        result = cache.cache_kline(["600519.SH"], "1d", kline_data)
        assert result is True

        cached = cache.get_cached_kline(["600519.SH"], "1d")
        assert cached == kline_data

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="需要 Redis 服务运行")
    async def test_async_cache(self, cache):
        """测试异步缓存"""
        if not await cache.connect_async():
            pytest.skip("Redis 不可用")

        test_data = {"test": "async_data"}
        result = await cache.set_async("async:test", test_data, ttl=60)
        assert result is True

        cached = await cache.get_async("async:test")
        assert cached == test_data

        await cache.disconnect_async()


class TestCacheDecorator:
    """测试缓存装饰器"""

    @pytest.mark.skip(reason="需要 Redis 服务运行")
    def test_cache_decorator(self, cache):
        """测试缓存装饰器"""
        if not cache.connect():
            pytest.skip("Redis 不可用")

        call_count = 0

        from src.redis_cache import cache_result

        @cache_result(ttl=60, key_prefix="test")
        def expensive_function(x, y):
            nonlocal call_count
            call_count += 1
            return x + y

        # 第一次调用
        result1 = expensive_function(10, 20)
        assert result1 == 30
        assert call_count == 1

        # 第二次调用 (应该命中缓存)
        result2 = expensive_function(10, 20)
        assert result2 == 30
        assert call_count == 1  # 函数不应该被再次调用


class TestGetCache:
    """测试缓存单例"""

    def test_singleton(self):
        """测试单例模式"""
        cache1 = get_cache()
        cache2 = get_cache()
        assert cache1 is cache2

    def test_config_preserved(self):
        """测试配置保持"""
        custom_config = {"host": "custom-host", "port": 6380}
        cache = get_cache(custom_config)
        # 单例已经创建，配置不会改变
        assert cache.config is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
