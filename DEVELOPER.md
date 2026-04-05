# 通达信 - LOSter AI 开发者指南

> 👨‍💻 面向开发者的详细文档，包括架构说明、扩展指南和最佳实践

## 📚 目录

1. [架构设计](#架构设计)
2. [核心模块](#核心模块)
3. [扩展开发](#扩展开发)
4. [数据格式](#数据格式)
5. [错误处理](#错误处理)
6. [性能优化](#性能优化)
7. [最佳实践](#最佳实践)

---

## 架构设计

### 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户层                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │ LOSter   │  │   Web    │  │   CLI    │  │  第三方   │       │
│  │   AI     │  │   Client │  │  Client  │  │  系统    │       │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘       │
│       │             │             │             │              │
│       └─────────────┴──────┬──────┴─────────────┘              │
└─────────────────────────────┼───────────────────────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │   API Gateway     │
                    │   (FastAPI)       │
                    └─────────┬─────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
┌───────▼────────┐   ┌────────▼───────┐   ┌───────▼────────┐
│  Quote API     │   │   Kline API    │   │   WebSocket    │
│   Handler      │   │    Handler     │   │    Server      │
└───────┬────────┘   └────────┬───────┘   └───────┬────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │   TDX Connector   │
                    │   (数据连接器)     │
                    └─────────┬─────────┘
                              │
                    ┌─────────▼─────────┐
                    │   通达信客户端     │
                    │   (TdxW.exe)      │
                    └───────────────────┘
```

### 模块依赖关系

```
src/
├── __init__.py          # 包初始化，导出公共接口
├── __main__.py          # 命令行入口
├── agent_server.py      # FastAPI 应用，依赖以下模块
│   ├── tdx_connector.py # 通达信数据连接器
│   ├── models.py        # Pydantic 数据模型
│   └── config.py        # 配置管理
└── utils/
    ├── logger.py        # 日志工具
    └── helpers.py       # 辅助函数
```

---

## 核心模块

### 1. TDX Connector (`tdx_connector.py`)

负责与通达信客户端通信，封装底层 API 调用。

#### 核心类

```python
class TdxConnector:
    """通达信数据连接器"""

    def __init__(self, install_path: str, plugin_path: str):
        """初始化连接器"""
        pass

    def connect(self) -> bool:
        """连接通达信客户端"""
        pass

    def disconnect(self):
        """断开连接"""
        pass

    def get_market_data(self, stock_code: str, period: str,
                        count: int, adjust: str) -> pd.DataFrame:
        """获取 K 线数据"""
        pass

    def get_market_snapshot(self, stock_code: str) -> dict:
        """获取实时行情快照"""
        pass

    def get_stock_info(self, stock_code: str) -> dict:
        """获取股票基础信息"""
        pass
```

#### 关键方法说明

| 方法 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| `get_market_data` | stock_code, period, count, adjust | DataFrame | K 线数据 |
| `get_market_snapshot` | stock_code | dict | 实时行情 |
| `get_stock_info` | stock_code | dict | 股票信息 |
| `get_divid_factors` | stock_code | list | 分红送配 |
| `send_warn` | stock_code, condition | bool | 发送预警 |

### 2. Agent Server (`agent_server.py`)

FastAPI Web 服务，提供 REST API 和 WebSocket 接口。

#### 路由组织

```python
# 健康检查
@app.get("/api/health")
async def health_check(): ...

# 行情查询
@app.post("/api/quote")
async def get_quote(request: QuoteRequest): ...

# K 线数据
@app.post("/api/kline")
async def get_kline(request: KlineRequest): ...

# WebSocket
@app.websocket("/ws/quote")
async def websocket_quote(websocket: WebSocket): ...
```

### 3. Models (`models.py`)

Pydantic 数据模型，用于请求/响应验证。

```python
class QuoteRequest(BaseModel):
    stock_code: str
    fields: Optional[List[str]] = None

class QuoteResponse(BaseModel):
    stock_code: str
    price: float
    change: float
    change_percent: float
    volume: int
    amount: float
    timestamp: datetime

class KlineRequest(BaseModel):
    stock_code: str
    period: str = "1d"
    count: int = 100
    adjust: str = "qfq"
```

---

## 扩展开发

### 添加新的 API 接口

#### 步骤 1: 定义数据模型

```python
# src/models.py
class CustomRequest(BaseModel):
    stock_code: str
    param1: str
    param2: int

class CustomResponse(BaseModel):
    stock_code: str
    result: dict
```

#### 步骤 2: 实现 Connector 方法

```python
# src/tdx_connector.py
def get_custom_data(self, stock_code: str, param1: str,
                    param2: int) -> dict:
    """获取自定义数据"""
    # 实现你的逻辑
    return {"data": "..."}
```

#### 步骤 3: 添加 API 路由

```python
# src/agent_server.py
@app.post("/api/custom", response_model=CustomResponse)
async def get_custom(request: CustomRequest):
    """获取自定义数据"""
    connector = get_connector()
    result = connector.get_custom_data(
        request.stock_code,
        request.param1,
        request.param2
    )
    return CustomResponse(
        stock_code=request.stock_code,
        result=result
    )
```

### 添加自定义指标

```python
# src/indicators.py
import numpy as np
import pandas as pd

def calculate_ma(data: pd.Series, period: int) -> pd.Series:
    """计算移动平均线"""
    return data.rolling(window=period).mean()

def calculate_macd(data: pd.Series,
                   fast: int = 12,
                   slow: int = 26,
                   signal: int = 9) -> dict:
    """计算 MACD 指标"""
    exp1 = data.ewm(span=fast, adjust=False).mean()
    exp2 = data.ewm(span=slow, adjust=False).mean()
    macd = exp1 - exp2
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    histogram = macd - signal_line
    return {
        "macd": macd.tolist(),
        "signal": signal_line.tolist(),
        "histogram": histogram.tolist()
    }
```

### 扩展 LOSter AI Skill

编辑 `skills/tdx-los/handler.js`:

```javascript
// 添加新的处理函数
async function handleCustomQuery(query) {
    const stockCode = extractStockCode(query);
    const response = await fetch('http://localhost:8000/api/custom', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            stock_code: stockCode,
            param1: 'value',
            param2: 100
        })
    });
    const data = await response.json();
    return formatResponse(data);
}

// 注册到触发器
module.exports = {
    triggers: ['自定义查询', 'custom query'],
    handler: handleCustomQuery
};
```

---

## 数据格式

### K 线数据格式

```json
{
  "stock_code": "600519.SH",
  "period": "1d",
  "adjust": "qfq",
  "data": [
    {
      "datetime": "2026-03-17",
      "open": 1750.00,
      "high": 1780.00,
      "low": 1745.00,
      "close": 1775.00,
      "volume": 1234567,
      "amount": 2187654321.00
    }
  ]
}
```

### 实时行情格式

```json
{
  "stock_code": "600519.SH",
  "name": "贵州茅台",
  "price": 1775.00,
  "change": 25.00,
  "change_percent": 1.43,
  "open": 1750.00,
  "high": 1780.00,
  "low": 1745.00,
  "prev_close": 1750.00,
  "volume": 1234567,
  "amount": 2187654321.00,
  "bid": 1774.50,
  "ask": 1775.50,
  "bid_size": 100,
  "ask_size": 200,
  "timestamp": "2026-03-18T09:35:20+08:00"
}
```

---

## 错误处理

### 错误码定义

```python
# src/exceptions.py
class TdxError(Exception):
    """通达信基础异常"""
    code = 1000
    message = "未知错误"

class TdxNotConnectedError(TdxError):
    """未连接通达信"""
    code = 1001
    message = "未连接通达信客户端"

class TdxTimeoutError(TdxError):
    """请求超时"""
    code = 1002
    message = "请求超时"

class TdxInvalidParameterError(TdxError):
    """参数错误"""
    code = 1003
    message = "无效的参数"
```

### 错误处理最佳实践

```python
from src.exceptions import TdxError, TdxTimeoutError

async def safe_get_quote(stock_code: str):
    """安全的获取行情"""
    try:
        connector = get_connector()
        return await connector.get_market_snapshot(stock_code)
    except TdxTimeoutError as e:
        logger.error(f"获取行情超时：{stock_code}")
        return {"error": "timeout", "message": str(e)}
    except TdxError as e:
        logger.error(f"通达信错误：{e.code} - {e.message}")
        return {"error": "tdx_error", "message": e.message}
    except Exception as e:
        logger.exception(f"未知错误：{e}")
        return {"error": "unknown", "message": str(e)}
```

---

## 性能优化

### 1. 数据缓存

```python
from functools import lru_cache
from datetime import datetime, timedelta

class CachedTdxConnector(TdxConnector):
    """带缓存的连接器"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._cache = {}
        self._cache_ttl = timedelta(seconds=30)

    def get_market_snapshot(self, stock_code: str) -> dict:
        """获取行情 (带缓存)"""
        now = datetime.now()

        # 检查缓存
        if stock_code in self._cache:
            cached_at, data = self._cache[stock_code]
            if now - cached_at < self._cache_ttl:
                return data

        # 刷新缓存
        data = super().get_market_snapshot(stock_code)
        self._cache[stock_code] = (now, data)
        return data
```

### 2. 连接池

```python
from contextlib import asynccontextmanager

class TdxConnectionPool:
    """连接池"""

    def __init__(self, max_connections: int = 10):
        self.max_connections = max_connections
        self._pool = []
        self._in_use = set()

    @asynccontextmanager
    async def get_connection(self):
        """获取连接"""
        if not self._pool:
            connector = TdxConnector(...)
            await connector.connect()
            self._pool.append(connector)

        conn = self._pool.pop()
        self._in_use.add(conn)

        try:
            yield conn
        finally:
            self._in_use.remove(conn)
            self._pool.append(conn)
```

### 3. 异步批量查询

```python
import asyncio

async def batch_get_quotes(stock_codes: List[str]) -> List[dict]:
    """批量获取行情"""
    connector = get_connector()

    tasks = [
        connector.get_market_snapshot(code)
        for code in stock_codes
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    return [
        {"code": code, "data": result}
        if not isinstance(result, Exception)
        else {"code": code, "error": str(result)}
        for code, result in zip(stock_codes, results)
    ]
```

---

## 最佳实践

### 1. 日志记录

```python
import logging

logger = logging.getLogger("tdx-loster")

def setup_logging(config):
    """配置日志"""
    logging.basicConfig(
        level=getattr(logging, config.logging.level),
        format=config.logging.format,
        handlers=[
            logging.FileHandler(config.logging.file),
            logging.StreamHandler()
        ]
    )
```

### 2. 配置管理

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """应用配置"""
    tdx_install_path: str = "D:/Tdx64"
    tdx_plugin_path: str = "D:/Tdx64/PYPlugins/sys"
    server_host: str = "0.0.0.0"
    server_port: int = 8000
    debug: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
```

### 3. 单元测试

```python
import pytest
from src.tdx_connector import TdxConnector

class TestTdxConnector:
    """连接器测试"""

    @pytest.fixture
    def connector(self):
        conn = TdxConnector(...)
        conn.connect()
        yield conn
        conn.disconnect()

    def test_get_quote(self, connector):
        result = connector.get_market_snapshot("600519.SH")
        assert result is not None
        assert "price" in result

    def test_invalid_stock(self, connector):
        with pytest.raises(TdxError):
            connector.get_market_snapshot("INVALID")
```

---

## 调试技巧

### 1. 启用调试日志

```yaml
# config.yaml
logging:
  level: "DEBUG"
```

### 2. 使用 Postman 测试 API

导入 OpenAPI 规范：`http://localhost:8000/openapi.json`

### 3. WebSocket 调试

使用 [WebSocket King](https://chrome.google.com/webstore/detail/websocket-king) 等浏览器插件

---

<div align="center">

**Happy Coding! 🚀**

[返回首页](README.md) | [查看使用指南](USAGE.md)

</div>
