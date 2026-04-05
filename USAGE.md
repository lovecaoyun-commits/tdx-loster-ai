# 通达信 - LOSter AI 联动服务使用指南

## 快速开始

### 1. 环境准备

确保已安装：
- 通达信客户端 (D:/Tdx64/)
- Python 3.11+
- Node.js 18+

### 2. 安装依赖

```bash
cd tdx-loster-ai
pip install -r requirements.txt
```

### 3. 配置服务

复制配置文件：
```bash
cp config.example.yaml config.yaml
```

编辑 `config.yaml`，配置通达信路径和其他参数。

### 4. 启动服务

```bash
python -m src.agent_server
```

服务将在 http://localhost:8000 启动

### 5. 测试连接

```bash
curl http://localhost:8000/api/health
```

## API 使用示例

### 获取实时行情

```bash
curl -X POST http://localhost:8000/api/quote \
  -H "Content-Type: application/json" \
  -d '{"stock_code": "600519.SH"}'
```

### 获取 K 线数据

```bash
curl -X POST http://localhost:8000/api/kline \
  -H "Content-Type: application/json" \
  -d '{
    "stock_list": ["688318.SH"],
    "period": "1d",
    "count": 30
  }'
```

### 获取股票信息

```bash
curl -X POST http://localhost:8000/api/stock-info \
  -H "Content-Type: application/json" \
  -d '{"stock_code": "600519.SH"}'
```

## Python SDK 使用

```python
from src.tdx_connector import get_connector

# 获取连接器
connector = get_connector()

# 获取 K 线数据
data = connector.get_market_data(
    stock_list=["688318.SH"],
    period="1d",
    count=30
)
print(data)

# 获取实时行情
snapshot = connector.get_market_snapshot(stock_code="600519.SH")
print(snapshot)
```

## SKILL 集成

### 在 LOSter AI 中使用

1. 确保 Agent Server 正在运行
2. 在 LOSter AI 中自然语言输入：
   - "查询贵州茅台的股价"
   - "获取 688318 的日线数据"
   - "分析今天涨停的股票"

### 自定义触发词

编辑 `skills/tdx-los/SKILL.md`，在 `triggers` 数组中添加更多触发词。

## WebSocket 使用

### 实时行情推送

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/quote');

ws.onopen = () => {
    ws.send(JSON.stringify({
        stock_code: '600519.SH'
    }));
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('实时行情:', data);
};
```

## 故障排查

### 1. 通达信连接失败

确保：
- 通达信客户端已启动并登录
- 路径配置正确 (D:/Tdx64/)
- Python 插件可用

### 2. 数据获取超时

检查：
- 网络连接
- 通达信服务器状态
- 增加 timeout 配置

### 3. SKILL 不触发

确认：
- 触发词匹配
- SKILL 已正确安装
- Agent Server 正在运行

## 高级功能

### 自定义指标分析

```python
from src.tdx_connector import get_connector

connector = get_connector()

# 获取数据后自行计算指标
data = connector.get_market_data(
    stock_list=["688318.SH"],
    period="1d",
    count=60
)

# 计算 MA、MACD 等指标
# ... 自定义分析逻辑
```

### 批量数据获取

```python
# 批量获取多只股票数据
stock_list = ["600519.SH", "000001.SZ", "300750.SZ"]
data = connector.get_market_data(
    stock_list=stock_list,
    period="1d",
    count=30
)
```

### 自定义预警

```python
# 设置价格预警
connector.send_warn(
    stock_list=["600519.SH"],
    price_list=[1800.0],
    reason="目标价预警"
)
```

## 性能优化

### 1. 使用缓存

```python
# 刷新缓存
connector.refresh_cache(market="AG")
```

### 2. 批量请求

合并多个查询为一个请求，减少网络开销。

### 3. 异步处理

使用异步 API 处理大量并发请求。

## 安全建议

1. 不要将 config.yaml 提交到版本控制
2. 使用环境变量存储敏感信息
3. 限制 API 访问权限
4. 启用日志审计

## 扩展开发

### 添加新 API 接口

1. 在 `src/tdx_connector.py` 中添加新方法
2. 在 `src/agent_server.py` 中添加路由
3. 更新 `skills/tdx-los/handler.js` 处理逻辑

### 自定义 SKILL

参考 `skills/tdx-los/` 目录结构，创建新的 SKILL。

## 支持与反馈

- GitHub Issues: 提交问题和功能请求
- 文档：查看 README.md 和此使用指南
