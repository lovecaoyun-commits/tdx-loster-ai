"""
分布式数据缓存模块
使用 Redis 加速批量数据获取，支持多进程/多机共享缓存
"""

import logging
import json
import hashlib
from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import time

logger = logging.getLogger(__name__)

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis 未安装，请运行：pip install redis")

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    logger.warning("Pandas 未安装")


class CacheBackend(Enum):
    """缓存后端类型"""
    MEMORY = "memory"  # 内存缓存
    REDIS = "redis"    # Redis 缓存


@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    value: Any
    created_at: float  # 创建时间戳
    expires_at: float  # 过期时间戳
    hit_count: int = 0  # 命中次数
    last_accessed: float = 0.0  # 最后访问时间


class MemoryCache:
    """内存缓存实现（单机版）"""

    def __init__(self, max_size: int = 10000, default_ttl: int = 3600):
        """
        初始化内存缓存

        Args:
            max_size: 最大缓存条目数
            default_ttl: 默认生存时间（秒）
        """
        self._cache: Dict[str, CacheEntry] = {}
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._hits = 0
        self._misses = 0

    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """生成缓存键"""
        key_parts = [prefix]

        for arg in args:
            key_parts.append(str(arg))

        for k, v in sorted(kwargs.items()):
            key_parts.append(f"{k}={v}")

        key_string = ":".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()

    def _is_expired(self, entry: CacheEntry) -> bool:
        """检查是否过期"""
        return time.time() > entry.expires_at

    def get(self, prefix: str, *args, **kwargs) -> Optional[Any]:
        """获取缓存"""
        key = self._generate_key(prefix, *args, **kwargs)

        if key not in self._cache:
            self._misses += 1
            return None

        entry = self._cache[key]

        if self._is_expired(entry):
            del self._cache[key]
            self._misses += 1
            return None

        entry.hit_count += 1
        entry.last_accessed = time.time()
        self._hits += 1

        return entry.value

    def set(self, prefix: str, value: Any, ttl: Optional[int] = None,
            *args, **kwargs) -> str:
        """设置缓存"""
        key = self._generate_key(prefix, *args, **kwargs)
        now = time.time()
        ttl = ttl if ttl is not None else self._default_ttl

        # 如果缓存已满，删除最久未使用的条目
        if len(self._cache) >= self._max_size:
            self._evict_lru()

        entry = CacheEntry(
            key=key,
            value=value,
            created_at=now,
            expires_at=now + ttl,
            last_accessed=now
        )

        self._cache[key] = entry
        return key

    def delete(self, prefix: str, *args, **kwargs) -> bool:
        """删除缓存"""
        key = self._generate_key(prefix, *args, **kwargs)

        if key in self._cache:
            del self._cache[key]
            return True
        return False

    def clear(self, prefix: Optional[str] = None) -> int:
        """
        清空缓存

        Args:
            prefix: 如果提供，只删除特定前缀的缓存

        Returns:
            删除的条目数
        """
        if prefix is None:
            count = len(self._cache)
            self._cache.clear()
            return count

        keys_to_delete = [
            key for key in self._cache.keys()
            if key.startswith(prefix)
        ]

        for key in keys_to_delete:
            del self._cache[key]

        return len(keys_to_delete)

    def _evict_lru(self) -> None:
        """删除最久未使用的条目"""
        if not self._cache:
            return

        lru_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k].last_accessed
        )

        del self._cache[lru_key]

    def stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0.0

        return {
            "size": len(self._cache),
            "max_size": self._max_size,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": f"{hit_rate:.2%}"
        }


class RedisCache:
    """Redis 缓存实现（分布式）"""

    def __init__(self, host: str = 'localhost', port: int = 6379,
                 db: int = 0, password: Optional[str] = None,
                 default_ttl: int = 3600):
        """
        初始化 Redis 缓存

        Args:
            host: Redis 主机地址
            port: Redis 端口
            db: Redis 数据库编号
            password: Redis 密码
            default_ttl: 默认生存时间（秒）
        """
        if not REDIS_AVAILABLE:
            raise RuntimeError("Redis 客户端未安装，请运行：pip install redis")

        self._redis = redis.Redis(
            host=host,
            port=port,
            db=db,
            password=password,
            decode_responses=True
        )
        self._default_ttl = default_ttl
        self._prefix = "tdx_ai:"

        # 测试连接
        try:
            self._redis.ping()
            logger.info(f"Redis 连接成功：{host}:{port}")
        except redis.ConnectionError as e:
            logger.warning(f"Redis 连接失败：{e}")
            raise

    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """生成缓存键"""
        key_parts = [self._prefix, prefix]

        for arg in args:
            key_parts.append(str(arg))

        for k, v in sorted(kwargs.items()):
            key_parts.append(f"{k}={v}")

        return ":".join(key_parts)

    def get(self, prefix: str, *args, **kwargs) -> Optional[Any]:
        """获取缓存"""
        key = self._generate_key(prefix, *args, **kwargs)

        try:
            value = self._redis.get(key)

            if value is None:
                return None

            # 尝试反序列化 JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value

        except redis.RedisError as e:
            logger.error(f"Redis GET 错误：{e}")
            return None

    def set(self, prefix: str, value: Any, ttl: Optional[int] = None,
            *args, **kwargs) -> str:
        """设置缓存"""
        key = self._generate_key(prefix, *args, **kwargs)
        ttl = ttl if ttl is not None else self._default_ttl

        try:
            # 序列化值
            if isinstance(value, (dict, list, tuple)):
                value_str = json.dumps(value, ensure_ascii=False)
            else:
                value_str = str(value)

            self._redis.setex(key, ttl, value_str)
            return key

        except redis.RedisError as e:
            logger.error(f"Redis SET 错误：{e}")
            return ""

    def delete(self, prefix: str, *args, **kwargs) -> bool:
        """删除缓存"""
        key = self._generate_key(prefix, *args, **kwargs)

        try:
            return bool(self._redis.delete(key))
        except redis.RedisError as e:
            logger.error(f"Redis DELETE 错误：{e}")
            return False

    def clear(self, prefix: Optional[str] = None) -> int:
        """清空缓存"""
        pattern = f"{self._prefix}{prefix}*" if prefix else f"{self._prefix}*"

        try:
            keys = self._redis.keys(pattern)

            if not keys:
                return 0

            return self._redis.delete(*keys)

        except redis.RedisError as e:
            logger.error(f"Redis CLEAR 错误：{e}")
            return 0

    def stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        try:
            info = self._redis.info('stats')
            keyspace = self._redis.info('keyspace')

            pattern = f"{self._prefix}*"
            keys = self._redis.keys(pattern)

            return {
                "size": len(keys),
                "hits": info.get('keyspace_hits', 0),
                "misses": info.get('keyspace_misses', 0),
                "hit_rate": "N/A",
                "redis_info": {
                    "connected_clients": info.get('connected_clients', 0),
                    "used_memory_human": info.get('used_memory_human', 'N/A'),
                    "total_connections_received": info.get('total_connections_received', 0)
                }
            }

        except redis.RedisError as e:
            logger.error(f"Redis STATS 错误：{e}")
            return {"error": str(e)}


class DistributedCache:
    """
    分布式缓存管理器
    自动选择内存缓存或 Redis 缓存
    """

    def __init__(self, backend: CacheBackend = CacheBackend.MEMORY,
                 redis_config: Optional[Dict[str, Any]] = None,
                 max_size: int = 10000, default_ttl: int = 3600):
        """
        初始化分布式缓存

        Args:
            backend: 缓存后端类型
            redis_config: Redis 配置（当 backend=REDIS 时）
            max_size: 最大缓存条目数（内存缓存）
            default_ttl: 默认生存时间（秒）
        """
        self.backend = backend

        if backend == CacheBackend.REDIS:
            config = redis_config or {}
            try:
                self._cache = RedisCache(
                    host=config.get('host', 'localhost'),
                    port=config.get('port', 6379),
                    db=config.get('db', 0),
                    password=config.get('password'),
                    default_ttl=default_ttl
                )
                logger.info("使用 Redis 缓存后端")
            except (RuntimeError, redis.ConnectionError) as e:
                logger.warning(f"Redis 不可用，降级为内存缓存：{e}")
                self._cache = MemoryCache(max_size=max_size, default_ttl=default_ttl)
                self.backend = CacheBackend.MEMORY
        else:
            self._cache = MemoryCache(max_size=max_size, default_ttl=default_ttl)
            logger.info("使用内存缓存后端")

    def get_stock_data(self, stock_code: str, start_date: str,
                       end_date: str) -> Optional[Any]:
        """获取股票数据缓存"""
        return self._cache.get('stock_data', stock_code, start_date, end_date)

    def set_stock_data(self, stock_code: str, start_date: str,
                       end_date: str, data: Any,
                       ttl: Optional[int] = None) -> str:
        """设置股票数据缓存"""
        return self._cache.set('stock_data', data, ttl,
                               stock_code, start_date, end_date)

    def get_factor_data(self, stock_code: str, date: str,
                        factor_name: str) -> Optional[float]:
        """获取因子数据缓存"""
        return self._cache.get('factor', stock_code, date, factor_name)

    def set_factor_data(self, stock_code: str, date: str,
                        factor_name: str, value: float,
                        ttl: Optional[int] = None) -> str:
        """设置因子数据缓存"""
        return self._cache.set('factor', value, ttl,
                               stock_code, date, factor_name)

    def get(self, prefix: str, *args, **kwargs) -> Optional[Any]:
        """通用获取缓存"""
        return self._cache.get(prefix, *args, **kwargs)

    def set(self, prefix: str, value: Any, ttl: Optional[int] = None,
            *args, **kwargs) -> str:
        """通用设置缓存"""
        return self._cache.set(prefix, value, ttl, *args, **kwargs)

    def delete(self, prefix: str, *args, **kwargs) -> bool:
        """删除缓存"""
        return self._cache.delete(prefix, *args, **kwargs)

    def clear(self, prefix: Optional[str] = None) -> int:
        """清空缓存"""
        return self._cache.clear(prefix)

    def stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        return self._cache.stats()


# 全局缓存实例
_global_cache: Optional[DistributedCache] = None


def get_cache(backend: CacheBackend = CacheBackend.MEMORY,
              redis_config: Optional[Dict[str, Any]] = None) -> DistributedCache:
    """获取全局缓存实例"""
    global _global_cache

    if _global_cache is None:
        _global_cache = DistributedCache(backend=backend, redis_config=redis_config)

    return _global_cache


def reset_cache() -> None:
    """重置全局缓存"""
    global _global_cache
    _global_cache = None
