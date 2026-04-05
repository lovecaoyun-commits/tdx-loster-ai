# 功能扩展指南

本文档介绍 **通达信 - LOSter AI 联动服务** 的高级功能：**Redis 数据缓存层** 和 **条件选股功能**。

---

## 📦 Redis 数据缓存层

### 功能概述

Redis 缓存层为股票数据查询提供高性能缓存支持，显著降低重复查询的延迟，提升系统响应速度。

#### 核心优势

- ⚡ **性能提升** - 缓存命中率可达 80%+，查询延迟降低 10 倍
- 🕐 **灵活 TTL** - 不同类型数据采用不同过期策略
- 🔄 **异步支持** - 完整的异步 API，适配高并发场景
- 📊 **统计监控** - 实时查看缓存命中率和内存使用

---

### 安装 Redis

#### Windows 安装

```bash
# 使用 Winget 安装
winget install Microsoft.OpenStore.Redist

# 下载 Windows 版本
# 访问：https://github.com/microsoftarchive/redis/releases
# 下载 Redis-x64-3.0.504.msi 并安装

# 启动 Redis 服务
redis-server.exe
```

#### macOS 安装

```bash
brew install redis
brew services start redis
```

#### Linux 安装

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install redis-server
sudo systemctl start redis

# CentOS/RHEL
sudo yum install redis
sudo systemctl start redis
```

---

### 配置 Redis

#### 1. 更新环境变量

复制 `.env.example` 并配置 Redis：

```bash
# Redis 主机地址
REDIS_HOST=localhost

# Redis 端口
REDIS_PORT=6379

# Redis 数据库
REDIS_DB=0

# Redis 密码 (可选)
REDIS_PASSWORD=

# 缓存过期时间 (秒)
REDIS_QUOTE_TTL=30        # 行情快照 30 秒
REDIS_KLINE_TTL=60        # K 线数据 1 分钟
REDIS_STOCK_INFO_TTL=3600 # 股票信息 1 小时
```

#### 2. 更新 config.yaml

```yaml
redis:
  enabled: true
  host: "localhost"
  port: 6379
  db: 0
  password: ""
  default_ttl: 300
  quote_ttl: 30
  kline_ttl: 60
  stock_info_ttl: 3600
```

---

### 使用示例

#### Python API 使用

```python
from src.redis_cache import get_cache, RedisCacheConfig

# 获取缓存实例
cache = get_cache({
    "host": "localhost",
    "port": 6379,
    "db": 0
})

# 连接 Redis
cache.connect()

# 缓存行情数据
quote_data = {"price": 1800.5, "change": 2.5}
cache.cache_quote("600519.SH", quote_data)

# 获取缓存的行情
cached_quote = cache.get_cached_quote("600519.SH")
print(cached_quote)  # {'price': 1800.5, 'change': 2.5}

# 缓存 K 线数据
kline_data = {"600519.SH": [{"Close": 1800.5, "Open": 1790.0}]}
cache.cache_kline(["600519.SH"], "1d", kline_data)

# 获取缓存统计
stats = cache.get_stats()
print(f"命中率：{stats['hit_rate']}%")

# 异步使用
import asyncio

async def async_example():
    await cache.connect_async()

    # 异步设置缓存
    await cache.cache_quote_async("000001.SZ", {"price": 20.5})

    # 异步获取缓存
    quote = await cache.get_cached_quote_async("000001.SZ")
    print(quote)

    await cache.disconnect_async()

asyncio.run(async_example())
```

#### 使用缓存装饰器

```python
from src.redis_cache import cache_result, cache_result_async

# 同步装饰器
@cache_result(ttl=300, key_prefix="stock")
def get_expensive_stock_data(stock_code: str):
    # 耗时操作
    return {"price": 100.0}

# 第一次调用会执行函数
result1 = get_expensive_stock_data("600519.SH")

# 第二次调用直接返回缓存 (300 秒内)
result2 = get_expensive_stock_data("600519.SH")

# 异步装饰器
@cache_result_async(ttl=60, key_prefix="quote")
async def get_quote_async(stock_code: str):
    # 异步获取行情
    return {"price": 100.0}
```

---

### HTTP API 接口

#### 获取缓存统计

```bash
curl http://localhost:8000/api/cache/stats
```

响应：
```json
{
  "success": true,
  "data": {
    "keyspace_hits": 1250,
    "keyspace_misses": 300,
    "hit_rate": 80.65,
    "connected_clients": 5,
    "used_memory": "1.2M",
    "used_memory_peak": "2.5M"
  },
  "timestamp": "2026-03-18T10:00:00"
}
```

#### 清空缓存

```bash
curl -X DELETE http://localhost:8000/api/cache/clear
```

---

### 性能优化建议

#### 1. 监控命中率

```python
def monitor_cache_performance(cache):
    stats = cache.get_stats()
    hit_rate = stats.get('hit_rate', 0)

    if hit_rate < 50:
        print("警告：缓存命中率低于 50%")
        # 可能需要调整 TTL 或增加缓存数据量
    elif hit_rate > 90:
        print("优秀：缓存命中率超过 90%")
```

#### 2. 合理设置 TTL

| 数据类型 | 推荐 TTL | 说明 |
|---------|---------|------|
| 行情快照 | 30 秒 | 实时性要求高 |
| K 线数据 | 1-5 分钟 | 盘后数据可延长 |
| 股票信息 | 1 小时 | 基本信息变化少 |
| 财务数据 | 1 天 | 财报季度更新 |

#### 3. 批量缓存预热

```python
# 开盘前预热热门股票缓存
hot_stocks = ["600519.SH", "000001.SZ", "300750.SZ"]

for stock in hot_stocks:
    quote = fetch_quote_from_tdx(stock)
    cache.cache_quote(stock, quote)
```

---

## 📈 条件选股功能

### 功能概述

条件选股功能支持基于多种技术指标和条件组合的股票筛选，帮助投资者快速发现符合特定策略的股票。

#### 支持的指标类型

| 指标 | 代码 | 说明 |
|------|------|------|
| 价格 | `price` | 当前股价 |
| 成交量 | `volume` | 成交股数 |
| 涨跌幅 | `change` | 当日涨跌幅 |
| 换手率 | `turnover` | 成交比例 |
| 振幅 | `amplitude` | 价格波动幅度 |
| 均线 | `ma` | 移动平均线 |
| 指数均线 | `ema` | 指数平滑移动平均 |
| MACD | `macd` | 平滑异同移动平均线 |
| KDJ | `kdj` | 随机指标 |
| RSI | `rsi` | 相对强弱指标 |
| 布林带 | `boll` | 布林通道 |

#### 支持的条件类型

| 条件 | 代码 | 说明 |
|------|------|------|
| 大于 | `>` | 指标值大于指定值 |
| 小于 | `<` | 指标值小于指定值 |
| 等于 | `=` | 指标值等于指定值 |
| 上穿 | `cross_above` | 指标从下方穿过指定值 |
| 下穿 | `cross_below` | 指标从上方穿过指定值 |
| 连续上涨 | `continuous_increase` | 连续 N 天上涨 |
| 连续下跌 | `continuous_decrease` | 连续 N 天下跌 |
| 区间 | `between` | 指标值在两个值之间 |

---

### 预定义策略

系统内置 6 种常用选股策略：

| 策略名称 | 代码 | 说明 | 风险等级 |
|---------|------|------|---------|
| 金叉策略 | `golden_cross` | 5 日均线上穿 20 日均线 | 中风险 |
| KDJ 低位 | `low_kdj` | K 值<20，超卖区域 | 低风险 |
| RSI 强势 | `high_rsi` | RSI>70，超买区域 | 高风险 |
| 放量策略 | `volume_surge` | 成交量是 5 日均量 2 倍+ | 中风险 |
| 连续上涨 | `continuous_increase` | 连续 3 天上涨 | 低风险 |
| 布林突破 | `boll_breakout` | 股价上穿布林上轨 | 高风险 |

---

### 使用示例

#### Python API 使用

```python
from src.stock_screener import (
    StockScreener, StockCondition,
    IndicatorType, ConditionType,
    PredefinedStrategies, create_screener
)
from src.tdx_connector import get_connector

# 获取数据连接器
connector = get_connector()
connector.initialize()

# 方法 1: 使用预定义策略
screener = create_screener(connector, strategy="low_kdj")
screener.set_stock_pool(["600519.SH", "000001.SZ", "300750.SZ"])
results = screener.screen()

for result in results:
    print(f"股票：{result.stock_code}, 价格：{result.current_price}, 评分：{result.score}")

# 方法 2: 自定义条件
screener = StockScreener(data_provider=connector)
screener.set_stock_pool(["600519.SH", "000001.SZ"])

# 添加条件：股价>100 且 RSI>70
screener.add_condition(StockCondition(
    indicator=IndicatorType.PRICE,
    condition=ConditionType.GREATER,
    value=100.0
))

screener.add_condition(StockCondition(
    indicator=IndicatorType.RSI,
    condition=ConditionType.GREATER,
    value=70,
    period=14
))

results = screener.screen()
for result in results:
    print(f"匹配股票：{result.stock_code}")
    print(f"  匹配条件：{result.matched_conditions}")
    print(f"  综合评分：{result.score}")

# 方法 3: 使用金叉策略
golden_cross_conditions = PredefinedStrategies.golden_cross()
screener = StockScreener(connector)
for condition in golden_cross_conditions:
    screener.add_condition(condition)

results = screener.screen()
```

---

### HTTP API 接口

#### 获取策略列表

```bash
curl http://localhost:8000/api/screen/strategies
```

响应：
```json
{
  "success": true,
  "data": [
    {
      "name": "golden_cross",
      "description": "金叉策略 - 5 日均线上穿 20 日均线",
      "risk": "中风险"
    },
    {
      "name": "low_kdj",
      "description": "KDJ 低位策略 - K 值<20，超卖区域",
      "risk": "低风险"
    },
    {
      "name": "volume_surge",
      "description": "放量策略 - 成交量是 5 日均量的 2 倍以上",
      "risk": "中风险"
    }
  ]
}
```

#### 执行条件选股

```bash
curl -X POST http://localhost:8000/api/screen \
  -H "Content-Type: application/json" \
  -d '{
    "stock_pool": ["600519.SH", "000001.SZ", "300750.SZ"],
    "strategy": "low_kdj",
    "max_results": 50
  }'
```

或者使用自定义条件：

```bash
curl -X POST http://localhost:8000/api/screen \
  -H "Content-Type: application/json" \
  -d '{
    "stock_pool": ["600519.SH", "000001.SZ"],
    "conditions": [
      {
        "indicator": "price",
        "condition": ">",
        "value": 100.0,
        "period": 1
      },
      {
        "indicator": "rsi",
        "condition": ">",
        "value": 70,
        "period": 14
      }
    ],
    "max_results": 50
  }'
```

响应：
```json
{
  "success": true,
  "data": {
    "count": 2,
    "results": [
      {
        "stock_code": "600519.SH",
        "stock_name": "贵州茅台",
        "match_time": "2026-03-18T10:30:00",
        "current_price": 1800.5,
        "change_percent": 2.5,
        "volume": 1000000,
        "amount": 1800500000,
        "matched_conditions": [
          "price > 100.0",
          "rsi > 70"
        ],
        "score": 85.5
      }
    ]
  },
  "timestamp": "2026-03-18T10:30:00"
}
```

---

### 自定义选股策略

#### 示例 1: 底部放量策略

```python
def bottom_volume_strategy():
    """底部放量策略：股价低位 + 成交量放大"""
    return [
        StockCondition(
            indicator=IndicatorType.PRICE,
            condition=ConditionType.LESS,
            value=50.0  # 低价股
        ),
        StockCondition(
            indicator=IndicatorType.VOLUME,
            condition=ConditionType.GREATER_EQUAL,
            value=2.0,  # 成交量是均量 2 倍
            extra_params={"volume_ratio": "5MA"}
        ),
        StockCondition(
            indicator=IndicatorType.KDJ,
            condition=ConditionType.LESS,
            value=30,  # KDJ 低位
            extra_params={"kdj_line": "k"}
        )
    ]
```

#### 示例 2: 趋势突破策略

```python
def trend_breakout_strategy():
    """趋势突破策略：均线多头 + 突破平台"""
    return [
        StockCondition(
            indicator=IndicatorType.MA,
            condition=ConditionType.GREATER,
            value=0,
            period=5,
            extra_params={"compare_ma": 10}  # 5 日线>10 日线
        ),
        StockCondition(
            indicator=IndicatorType.MA,
            condition=ConditionType.GREATER,
            value=0,
            period=10,
            extra_params={"compare_ma": 20}  # 10 日线>20 日线
        ),
        StockCondition(
            indicator=IndicatorType.PRICE,
            condition=ConditionType.CROSS_ABOVE,
            value=0,  # 股价突破 20 日新高
            extra_params={"breakout_days": 20}
        )
    ]
```

---

### 性能优化建议

#### 1. 批量查询优化

```python
# 使用 asyncio 批量查询
async def batch_screen(stocks, conditions):
    tasks = []
    for stock in stocks:
        task = screen_single_stock(stock, conditions)
        tasks.append(task)

    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if isinstance(r, StockResult)]
```

#### 2. 缓存股票池

```python
# 缓存板块成分股
def get_block_stocks_cached(block_name: str):
    cached = cache.get_cached_stock_info(f"block:{block_name}")
    if cached:
        return cached

    stocks = fetch_block_stocks(block_name)
    cache.cache_stock_info(f"block:{block_name}", stocks)
    return stocks
```

#### 3. 评分权重调整

```python
# 自定义评分权重
def custom_score(df, matched_conditions):
    score = 0.0

    # 匹配条件数量 (40%)
    score += len(matched_conditions) * 10

    # 涨跌幅 (30%)
    change = df['Change'].iloc[-1]
    score += max(0, change * 10)

    # 成交量 (20%)
    vol_ratio = df['Volume'].iloc[-1] / df['Volume'].rolling(5).mean().iloc[-1]
    score += min(vol_ratio * 10, 20)

    # RSI 强度 (10%)
    rsi = df['RSI'].iloc[-1]
    if 50 < rsi < 70:
        score += 10

    return score
```

---

## 🔧 故障排查

### Redis 连接问题

#### 问题：无法连接 Redis

```bash
# 检查 Redis 是否运行
redis-cli ping
# 应该返回：PONG

# 检查防火墙
# Windows: 确保 6379 端口开放
# Linux: sudo ufw allow 6379

# 检查配置文件
redis-cli CONFIG GET bind
redis-cli CONFIG GET port
```

### 选股结果为空

#### 可能原因：
1. 条件过于严格
2. 股票池为空
3. 数据未准备好

```python
# 调试示例
screener = StockScreener(connector)
print(f"股票池：{screener.stock_pool}")
print(f"条件数量：{len(screener.conditions)}")

# 放宽条件测试
screener.conditions.clear()
screener.add_condition(StockCondition(
    indicator=IndicatorType.PRICE,
    condition=ConditionType.GREATER,
    value=0.01  # 几乎无条件
))
results = screener.screen()
print(f"结果数量：{len(results)}")
```

---

## 📚 参考资料

- [Redis 官方文档](https://redis.io/documentation)
- [技术指标计算公式](https://www.investopedia.com/technical-analysis-4689657)
- [通达信 Python API 文档](https://github.com/lobsterai/tdx-loster-ai/blob/main/DEVELOPER.md)

---

**提示**: 股市有风险，投资需谨慎。本工具仅供技术分析参考，不构成投资建议。
