"""
Redis 数据缓存层
为通达信数据查询提供高性能缓存支持，减少重复查询延迟
"""

import json
import hashlib
import logging
from typing import Any, Dict, List, Optional, Union
from datetime import timedelta
import asyncio

try:
    import redis
    from redis import asyncio as aioredis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None
    aioredis = None

logger = logging.getLogger(__name__)


class RedisCacheConfig:
    """Redis 缓存配置"""

    def __init__(self, config: dict = None):
        config = config or {}
        self.host = config.get("host", "localhost")
        self.port = config.get("port", 6379)
        self.db = config.get("db", 0)
        self.password = config.get("password", None)
        self.socket_timeout = config.get("socket_timeout", 5.0)
        self.socket_connect_timeout = config.get("socket_connect_timeout", 5.0)
        self.max_connections = config.get("max_connections", 50)
        self.decode_responses = config.get("decode_responses", True)
        self.encoding = config.get("encoding", "utf-8")

        # 缓存过期时间 (秒)
        self.default_ttl = config.get("default_ttl", 300)  # 5 分钟
        self.quote_ttl = config.get("quote_ttl", 30)  # 行情快照 30 秒
        self.kline_ttl = config.get("kline_ttl", 60)  # K 线数据 1 分钟
        self.stock_info_ttl = config.get("stock_info_ttl", 3600)  # 股票信息 1 小时


class RedisCache:
    """Redis 缓存管理器"""

    def __init__(self, config: RedisCacheConfig = None):
        self.config = config or RedisCacheConfig()
        self.client: Optional[redis.Redis] = None
        self.async_client: Optional[aioredis.Redis] = None
        self._connected = False
        self._async_connected = False

    def connect(self) -> bool:
        """建立同步连接"""
        if not REDIS_AVAILABLE:
            logger.error("Redis 库未安装")
            return False

        try:
            pool = redis.ConnectionPool(
                host=self.config.host,
                port=self.config.port,
                db=self.config.db,
                password=self.config.password,
                socket_timeout=self.config.socket_timeout,
                socket_connect_timeout=self.config.socket_connect_timeout,
                max_connections=self.config.max_connections,
                decode_responses=self.config.decode_responses,
                encoding=self.config.encoding
            )
            self.client = redis.Redis(connection_pool=pool)

            # 测试连接
            self.client.ping()
            self._connected = True
            logger.info(f"Redis 连接成功：{self.config.host}:{self.config.port}")
            return True
        except Exception as e:
            logger.error(f"Redis 连接失败：{e}")
            self._connected = False
            return False

    async def connect_async(self) -> bool:
        """建立异步连接"""
        if not REDIS_AVAILABLE:
            logger.error("Redis 库未安装")
            return False

        try:
            self.async_client = aioredis.Redis(
                host=self.config.host,
                port=self.config.port,
                db=self.config.db,
                password=self.config.password,
                socket_timeout=self.config.socket_timeout,
                socket_connect_timeout=self.config.socket_connect_timeout,
                decode_responses=self.config.decode_responses,
                encoding=self.config.encoding,
                max_connections=self.config.max_connections
            )

            # 测试连接
            await self.async_client.ping()
            self._async_connected = True
            logger.info(f"Redis 异步连接成功：{self.config.host}:{self.config.port}")
            return True
        except Exception as e:
            logger.error(f"Redis 异步连接失败：{e}")
            self._async_connected = False
            return False

    def disconnect(self):
        """关闭同步连接"""
        if self.client:
            self.client.close()
            self._connected = False
            logger.info("Redis 连接已关闭")

    async def disconnect_async(self):
        """关闭异步连接"""
        if self.async_client:
            await self.async_client.close()
            self._async_connected = False
            logger.info("Redis 异步连接已关闭")

    @property
    def connected(self) -> bool:
        """检查是否已连接"""
        return self._connected

    @property
    def async_connected(self) -> bool:
        """检查异步连接状态"""
        return self._async_connected

    def _generate_key(self, prefix: str, *args) -> str:
        """生成缓存键"""
        key_parts = [str(arg) for arg in args]
        key_string = ":".join(key_parts)
        hash_key = hashlib.md5(key_string.encode()).hexdigest()[:16]
        return f"{prefix}:{hash_key}"

    def get(self, key: str) -> Optional[Any]:
        """获取缓存数据"""
        if not self._connected:
            return None

        try:
            data = self.client.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"获取缓存失败：{key}, 错误：{e}")
            return None

    def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """设置缓存数据"""
        if not self._connected:
            return False

        try:
            data = json.dumps(value, ensure_ascii=False)
            ttl = ttl or self.config.default_ttl

            if ttl > 0:
                self.client.setex(key, ttl, data)
            else:
                self.client.set(key, data)

            logger.debug(f"缓存已设置：{key}, TTL={ttl}s")
            return True
        except Exception as e:
            logger.error(f"设置缓存失败：{key}, 错误：{e}")
            return False

    def delete(self, key: str) -> bool:
        """删除缓存"""
        if not self._connected:
            return False

        try:
            self.client.delete(key)
            logger.debug(f"缓存已删除：{key}")
            return True
        except Exception as e:
            logger.error(f"删除缓存失败：{key}, 错误：{e}")
            return False

    def exists(self, key: str) -> bool:
        """检查缓存是否存在"""
        if not self._connected:
            return False

        try:
            return bool(self.client.exists(key))
        except Exception as e:
            logger.error(f"检查缓存失败：{key}, 错误：{e}")
            return False

    def incr(self, key: str, amount: int = 1) -> Optional[int]:
        """自增数值"""
        if not self._connected:
            return None

        try:
            return self.client.incr(key, amount)
        except Exception as e:
            logger.error(f"自增失败：{key}, 错误：{e}")
            return None

    async def get_async(self, key: str) -> Optional[Any]:
        """异步获取缓存数据"""
        if not self._async_connected:
            return None

        try:
            data = await self.async_client.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"异步获取缓存失败：{key}, 错误：{e}")
            return None

    async def set_async(self, key: str, value: Any, ttl: int = None) -> bool:
        """异步设置缓存数据"""
        if not self._async_connected:
            return False

        try:
            data = json.dumps(value, ensure_ascii=False)
            ttl = ttl or self.config.default_ttl

            if ttl > 0:
                await self.async_client.setex(key, ttl, data)
            else:
                await self.async_client.set(key, data)

            logger.debug(f"异步缓存已设置：{key}, TTL={ttl}s")
            return True
        except Exception as e:
            logger.error(f"异步设置缓存失败：{key}, 错误：{e}")
            return False

    async def delete_async(self, key: str) -> bool:
        """异步删除缓存"""
        if not self._async_connected:
            return False

        try:
            await self.async_client.delete(key)
            logger.debug(f"异步缓存已删除：{key}")
            return True
        except Exception as e:
            logger.error(f"异步删除缓存失败：{key}, 错误：{e}")
            return False

    # ============== 股票数据缓存方法 ==============

    def cache_quote(self, stock_code: str, quote_data: dict) -> bool:
        """缓存行情快照"""
        key = self._generate_key("quote", stock_code)
        return self.set(key, quote_data, self.config.quote_ttl)

    def get_cached_quote(self, stock_code: str) -> Optional[dict]:
        """获取缓存的行情快照"""
        key = self._generate_key("quote", stock_code)
        return self.get(key)

    async def cache_quote_async(self, stock_code: str, quote_data: dict) -> bool:
        """异步缓存行情快照"""
        key = self._generate_key("quote", stock_code)
        return await self.set_async(key, quote_data, self.config.quote_ttl)

    async def get_cached_quote_async(self, stock_code: str) -> Optional[dict]:
        """异步获取缓存的行情快照"""
        key = self._generate_key("quote", stock_code)
        return await self.get_async(key)

    def cache_kline(self, stock_list: List[str], period: str, kline_data: dict) -> bool:
        """缓存 K 线数据"""
        key = self._generate_key("kline", ",".join(sorted(stock_list)), period)
        return self.set(key, kline_data, self.config.kline_ttl)

    def get_cached_kline(self, stock_list: List[str], period: str) -> Optional[dict]:
        """获取缓存的 K 线数据"""
        key = self._generate_key("kline", ",".join(sorted(stock_list)), period)
        return self.get(key)

    async def cache_kline_async(self, stock_list: List[str], period: str, kline_data: dict) -> bool:
        """异步缓存 K 线数据"""
        key = self._generate_key("kline", ",".join(sorted(stock_list)), period)
        return await self.set_async(key, kline_data, self.config.kline_ttl)

    async def get_cached_kline_async(self, stock_list: List[str], period: str) -> Optional[dict]:
        """异步获取缓存的 K 线数据"""
        key = self._generate_key("kline", ",".join(sorted(stock_list)), period)
        return await self.get_async(key)

    def cache_stock_info(self, stock_code: str, info_data: dict) -> bool:
        """缓存股票信息"""
        key = self._generate_key("stock_info", stock_code)
        return self.set(key, info_data, self.config.stock_info_ttl)

    def get_cached_stock_info(self, stock_code: str) -> Optional[dict]:
        """获取缓存的股票信息"""
        key = self._generate_key("stock_info", stock_code)
        return self.get(key)

    async def cache_stock_info_async(self, stock_code: str, info_data: dict) -> bool:
        """异步缓存股票信息"""
        key = self._generate_key("stock_info", stock_code)
        return await self.set_async(key, info_data, self.config.stock_info_ttl)

    async def get_cached_stock_info_async(self, stock_code: str) -> Optional[dict]:
        """异步获取缓存的股票信息"""
        key = self._generate_key("stock_info", stock_code)
        return await self.get_async(key)

    # ============== 统计方法 ==============

    def get_stats(self) -> dict:
        """获取缓存统计信息"""
        if not self._connected:
            return {}

        try:
            info = self.client.info("stats")
            return {
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "hit_rate": self._calculate_hit_rate(info),
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory_human", "N/A"),
                "used_memory_peak": info.get("used_memory_peak_human", "N/A")
            }
        except Exception as e:
            logger.error(f"获取统计信息失败：{e}")
            return {}

    def _calculate_hit_rate(self, info: dict) -> float:
        """计算命中率"""
        hits = info.get("keyspace_hits", 0)
        misses = info.get("keyspace_misses", 0)
        total = hits + misses
        if total == 0:
            return 0.0
        return round(hits / total * 100, 2)

    def clear_all(self) -> bool:
        """清空所有缓存 (谨慎使用)"""
        if not self._connected:
            return False

        try:
            self.client.flushdb()
            logger.warning("所有缓存已清空")
            return True
        except Exception as e:
            logger.error(f"清空缓存失败：{e}")
            return False


# ============== 单例模式 ==============

_cache_instance: Optional[RedisCache] = None

def get_cache(config: dict = None) -> RedisCache:
    """获取缓存实例"""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = RedisCache(RedisCacheConfig(config))
    return _cache_instance


# ============== 装饰器 ==============

def cache_result(ttl: int = 300, key_prefix: str = "cache"):
    """缓存装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            cache = get_cache()
            if not cache.connected:
                return func(*args, **kwargs)

            # 生成缓存键
            cache_key = cache._generate_key(
                key_prefix,
                func.__name__,
                *args,
                str(sorted(kwargs.items()))
            )

            # 尝试从缓存获取
            cached_data = cache.get(cache_key)
            if cached_data is not None:
                logger.debug(f"缓存命中：{cache_key}")
                return cached_data

            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            return result
        return wrapper
    return decorator


async def cache_result_async(ttl: int = 300, key_prefix: str = "cache"):
    """异步缓存装饰器"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            cache = get_cache()
            if not cache.async_connected:
                return await func(*args, **kwargs)

            # 生成缓存键
            cache_key = cache._generate_key(
                key_prefix,
                func.__name__,
                *args,
                str(sorted(kwargs.items()))
            )

            # 尝试从缓存获取
            cached_data = await cache.get_async(cache_key)
            if cached_data is not None:
                logger.debug(f"缓存命中：{cache_key}")
                return cached_data

            # 执行函数并缓存结果
            result = await func(*args, **kwargs)
            await cache.set_async(cache_key, result, ttl)
            return result
        return wrapper
    return decorator
