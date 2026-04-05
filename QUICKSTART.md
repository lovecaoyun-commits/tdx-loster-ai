# 快速开始指南

> 5 分钟快速上手通达信 - LOSter AI 联动服务

## 前置条件

✅ 已安装通达信客户端 (D:/Tdx64/)
✅ 已安装 Python 3.11+
✅ 通达信客户端已登录

## 安装步骤

### Step 1: 安装依赖

```bash
cd tdx-loster-ai
pip install -r requirements.txt
```

### Step 2: 启动服务

```bash
python -m src.agent_server
```

看到以下输出表示启动成功：

```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     通达信连接初始化成功：D:/Tdx64
```

### Step 3: 测试服务

打开浏览器访问：http://localhost:8000/api/health

或使用 curl：

```bash
curl http://localhost:8000/api/health
```

## 基本使用

### 查询股票行情

```bash
curl -X POST http://localhost:8000/api/quote \
  -H "Content-Type: application/json" \
  -d "{\"stock_code\": \"600519.SH\"}"
```

### 获取 K 线数据

```bash
curl -X POST http://localhost:8000/api/kline \
  -H "Content-Type: application/json" \
  -d "{\"stock_list\": [\"688318.SH\"], \"period\": \"1d\", \"count\": 30}"
```

### Python 调用

```python
from src.tdx_connector import get_connector

connector = get_connector()

# 获取行情
quote = connector.get_market_snapshot("600519.SH")
print(f"贵州茅台当前价：{quote.get('CurPrice')}")

# 获取 K 线
kline = connector.get_market_data(
    stock_list=["688318.SH"],
    period="1d",
    count=30
)
print(f"获取到{len(kline)}条数据")
```

## 使用 LOSter AI

在 LOSter AI 中输入：

```
查询贵州茅台的股价
```

或

```
获取 688318 的日线数据
```

## 下一步

- 📖 查看完整文档：[USAGE.md](USAGE.md)
- 🔧 配置选项：编辑 `config.yaml`
- 🧪 运行测试：`pytest tests/ -v`
- 🤝 参与贡献：[CONTRIBUTING.md](CONTRIBUTING.md)

## 常见问题

**Q: 服务启动失败？**
A: 确保通达信客户端已启动并登录

**Q: 数据返回为空？**
A: 检查股票代码格式（应为 600519.SH 格式）

**Q: 更多帮助？**
A: 查看 [FAQ.md](FAQ.md)

---

祝你使用愉快！🎉
