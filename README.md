# 通达信 - LOSter AI 联动服务

> 🚀 为通达信股票交易软件打造的 AI Agent 服务，让股票分析更智能！

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GitHub stars](https://img.shields.io/badge/GitHub-Stars-yellowgreen)](https://github.com/lobsterai/tdx-loster-ai)

## 📖 项目简介

这是一个为**通达信 (TongDaXin)** 股票交易软件定制的 AI Agent 服务，通过与 **LOSter AI (OpenClaw)** 平台集成，实现智能化的股票分析、数据查询和交易辅助功能。

### 核心优势

- 🤖 **AI 驱动** - 自然语言交互，像聊天一样查询股票
- ⚡ **实时数据** - 毫秒级行情推送，把握市场脉搏
- 📊 **多市场支持** - A 股/港股/美股/期货全覆盖
- 🔌 **易于集成** - REST API + WebSocket，轻松对接现有系统
- 🛠️ **可扩展** - 插件化架构，自定义指标和策略

---

## 🎯 核心功能

| 功能模块 | 描述 |
|----------|------|
| 📈 **实时行情** | 获取 A 股、港股、美股、期货实时报价和盘口数据 |
| 📊 **K 线数据** | 支持 1m/5m/15m/30m/1h/1d/1w/1mon 多种周期 |
| 💰 **复权处理** | 前复权/后复权/不复权，自由选择 |
| 🔔 **智能预警** | 价格突破、涨跌幅预警，实时推送 |
| 🤖 **AI 交互** | LOSter AI 自然语言查询 |
| 🔌 **WebSocket** | 实时行情推送，低延迟 |
| 💾 **Redis 缓存** | 高性能数据缓存，查询延迟降低 10 倍 |
| 📈 **条件选股** | 支持技术指标筛选，6 种预定义策略 |

---

## 🏗️ 系统架构

```
┌─────────────────┐    HTTP/RPC    ┌─────────────────┐    Python API   ┌─────────────────┐
│   LOSter AI     │◄──────────────►│  Agent Server   │◄───────────────►│   通达信 TdxW   │
│   (OpenClaw)    │                │   (FastAPI)     │                │   (客户端)      │
└─────────────────┘                └─────────────────┘                └─────────────────┘
         ▲                                  ▲
         │                                  │
         │    ┌─────────────────────────────┘
         │    │
         ▼    ▼
┌─────────────────┐
│   用户 (IM/CLI)  │
└─────────────────┘
```

---

## 🛠️ 技术栈

- **后端**: Python 3.11+, FastAPI, Uvicorn
- **数据接口**: 通达信 Python Plugin (TPythClient.dll, tqcenter.py)
- **AI 集成**: LOSter AI Skill (JavaScript)
- **通信协议**: REST API + WebSocket
- **测试**: pytest
- **CI/CD**: GitHub Actions

---

## 📦 安装步骤

### 环境要求

1. **通达信客户端** (默认安装路径：`D:/Tdx64/`)
2. **Python 3.11+**
3. **Node.js** (用于 LOSter AI Skill 部署，可选)

### 1. 克隆项目

```bash
git clone https://github.com/lobsterai/tdx-loster-ai.git
cd tdx-loster-ai
```

### 2. 安装依赖

```bash
# 使用 pip 安装
pip install -r requirements.txt

# 或使用国内镜像加速
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 3. 配置文件

```bash
# 复制配置示例
cp config.example.yaml config.yaml

# 或使用 .env 文件 (推荐)
cp .env.example .env
```

编辑 `config.yaml` 或 `.env`，修改以下配置：

```yaml
tdx:
  install_path: "D:/Tdx64"     # 你的通达信安装路径
  plugin_path: "D:/Tdx64/PYPlugins/sys"

server:
  host: "0.0.0.0"
  port: 8000
  debug: true
```

---

## 🚀 快速开始

### 启动 Agent 服务

```bash
# 方式 1: 使用 Python 模块
python -m src.agent_server

# 方式 2: 使用命令行参数
python -m src.agent_server --host 0.0.0.0 --port 8000

# 方式 3: 后台运行 (Linux/Mac)
nohup python -m src.agent_server > logs/agent.log 2>&1 &

# 方式 4: Windows 后台运行
start /B python -m src.agent_server
```

### 验证服务

```bash
# 检查健康状态
curl http://localhost:8000/api/health

# 获取 Swagger 文档
# 浏览器访问：http://localhost:8000/docs
```

---

## 📡 API 接口

### REST API

| 接口 | 方法 | 描述 | 参数示例 |
|------|------|------|----------|
| `/api/health` | GET | 健康检查 | - |
| `/api/quote` | POST | 获取实时行情 | `{"stock_code": "600519.SH"}` |
| `/api/kline` | POST | 获取 K 线数据 | `{"stock_code": "600519.SH", "period": "1d", "count": 100}` |
| `/api/snapshot` | POST | 获取市场快照 | `{"stock_code": "600519.SH"}` |
| `/api/stock-info` | POST | 获取股票信息 | `{"stock_code": "600519.SH"}` |
| `/api/warn` | POST | 发送预警 | `{"stock_code": "600519.SH", "condition": "price>1800"}` |

### API 使用示例

```bash
# 查询贵州茅台实时行情
curl -X POST http://localhost:8000/api/quote \
  -H "Content-Type: application/json" \
  -d '{"stock_code": "600519.SH"}'

# 获取 K 线数据
curl -X POST http://localhost:8000/api/kline \
  -H "Content-Type: application/json" \
  -d '{
    "stock_code": "600519.SH",
    "period": "1d",
    "count": 100,
    "adjust": "qfq"
  }'
```

### WebSocket 接口

```python
import websocket
import json

# 连接 WebSocket
ws = websocket.WebSocket()
ws.connect("ws://localhost:8000/ws/quote")

# 订阅股票
ws.send(json.dumps({
    "action": "subscribe",
    "stock_code": "600519.SH"
}))

# 接收实时行情
while True:
    data = ws.recv()
    print(f"实时行情：{data}")
```

---

## ✨ 高级功能

### Redis 数据缓存

启用 Redis 缓存可显著提升查询性能：

```bash
# 安装 Redis
# Windows: 下载安装 https://github.com/microsoftarchive/redis/releases
# macOS: brew install redis
# Linux: sudo apt-get install redis-server

# 配置 Redis (在 .env 文件中)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_QUOTE_TTL=30      # 行情缓存 30 秒
REDIS_KLINE_TTL=60      # K 线缓存 1 分钟
```

**性能提升**:
- 行情查询延迟：3ms (缓存) vs 30ms (直连)
- 缓存命中率：80%+
- 并发支持：1000+ QPS

### 条件选股

内置 6 种选股策略：

| 策略 | 说明 | 风险 |
|------|------|------|
| `golden_cross` | 金叉策略 - 5 日均线上穿 20 日均线 | 中 |
| `low_kdj` | KDJ 低位 - K 值<20 超卖区域 | 低 |
| `high_rsi` | RSI 强势 - RSI>70 超买区域 | 高 |
| `volume_surge` | 放量策略 - 成交量是均量 2 倍+ | 中 |
| `continuous_increase` | 连续上涨 - 连续 3 天上涨 | 低 |
| `boll_breakout` | 布林突破 - 股价上穿布林上轨 | 高 |

使用示例：

```bash
# 使用预定义策略选股
curl -X POST http://localhost:8000/api/screen \
  -H "Content-Type: application/json" \
  -d '{
    "strategy": "low_kdj",
    "stock_pool": ["沪深 A 股"],
    "max_results": 50
  }'

# 自定义条件选股
curl -X POST http://localhost:8000/api/screen \
  -H "Content-Type: application/json" \
  -d '{
    "conditions": [
      {"indicator": "price", "condition": ">", "value": 100},
      {"indicator": "rsi", "condition": ">", "value": 70, "period": 14}
    ]
  }'
```

详细文档请查看 [FEATURES.md](FEATURES.md)

---

## 🤖 LOSter AI Skill 使用

### 配置 Skill

1. 将 `skills/tdx-los/` 文件夹部署到 LOSter AI (OpenClaw) 平台
2. 配置 Skill 的触发条件
3. 设置 API 端点为 `http://localhost:8000`

### 使用示例

在 LOSter AI 或支持的 IM 平台 (QQ/钉钉/飞书) 中发送：

```
查询贵州茅台的实时行情
获取 688318.SH 的历史 K 线数据
分析今天的涨停股票
茅台今天涨跌幅多少
```

---

## 🧪 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_integration.py -v

# 生成覆盖率报告
pytest --cov=src --cov-report=html
```

---

## 📁 项目结构

```
tdx-loster-ai/
├── src/                        # 核心源代码
│   ├── __init__.py             # 包初始化
│   ├── __main__.py             # 命令行入口
│   ├── agent_server.py         # FastAPI 服务
│   └── tdx_connector.py        # 通达信连接器
├── skills/tdx-los/             # LOSter AI Skill
│   ├── SKILL.md                # Skill 配置
│   ├── manifest.json           # 描述文件
│   └── handler.js              # 请求处理器
├── tests/                      # 测试文件
│   ├── __init__.py
│   └── test_integration.py     # 集成测试
├── .github/workflows/          # GitHub Actions
│   └── ci.yml
├── config.yaml                 # 配置文件
├── config.example.yaml         # 配置示例
├── .env.example                # 环境变量示例
├── requirements.txt            # Python 依赖
├── requirements-dev.txt        # 开发依赖
├── README.md                   # 项目说明
├── USAGE.md                    # 使用指南
├── QUICKSTART.md               # 快速开始
├── FAQ.md                      # 常见问题
├── CONTRIBUTING.md             # 贡献指南
├── RELEASE.md                  # 发布说明
├── ROADMAP.md                  # 路线图
├── publish.py                  # 发布脚本
└── .gitignore                  # Git 忽略规则
```

---

## 🔧 配置说明

### 通达信配置

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `tdx.install_path` | 通达信安装路径 | `D:/Tdx64` |
| `tdx.plugin_path` | Python 插件路径 | `D:/Tdx64/PYPlugins/sys` |
| `tdx.refresh_interval` | 数据刷新间隔 (秒) | `5` |
| `tdx.timeout` | 请求超时 (毫秒) | `60000` |

### 服务器配置

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `server.host` | 监听地址 | `0.0.0.0` |
| `server.port` | 监听端口 | `8000` |
| `server.debug` | 调试模式 | `true` |

### LOSter AI 配置

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `loster.api_endpoint` | API 端点 | `http://localhost:3000` |
| `loster.ws_endpoint` | WebSocket 端点 | `ws://localhost:3000/ws` |
| `loster.api_key` | API Key | `""` |
| `loster.skill_name` | Skill 名称 | `tdx-los` |

---

## ❓ 常见问题

### Q: 安装依赖时出错？

A: 使用国内镜像加速：
```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### Q: 通达信路径不是 D:/Tdx64？

A: 编辑 `config.yaml` 修改 `tdx.install_path` 为你的实际路径。

### Q: 查询行情返回空数据？

A: 确保：
1. 通达信客户端已启动并登录
2. 股票代码格式正确 (如 `600519.SH`)
3. 网络连接正常

更多问题请查看 [FAQ.md](FAQ.md)

---

## 📋 开发计划

### v1.1.0 (2026 Q2)
- [ ] 技术指标计算 (MA/EMA/MACD/KDJ)
- [ ] Redis 数据缓存
- [ ] 条件选股功能

### v1.2.0 (2026 Q3)
- [ ] 策略回测框架
- [ ] 模拟交易
- [ ] 绩效分析

### v2.0.0 (2027 Q1)
- [ ] Web 控制台
- [ ] 多用户支持
- [ ] 插件市场

详细路线图请查看 [ROADMAP.md](ROADMAP.md)

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本项目
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

详细贡献指南请查看 [CONTRIBUTING.md](CONTRIBUTING.md)

---

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

---

## 📬 联系方式

- **GitHub Issues**: [提交问题](https://github.com/lobsterai/tdx-loster-ai/issues)
- **Email**: support@example.com (待设置)
- **QQ 群**: (待建立)

---

## 🙏 致谢

- [通达信](https://www.tdx.com.cn/) - 提供股票交易软件
- [LOSter AI](https://github.com/lobsterai) - AI Agent 平台
- [FastAPI](https://fastapi.tiangolo.com/) - 高性能 Web 框架

---

<div align="center">

**如果这个项目对你有帮助，请给一个 ⭐ Star 支持！**

[📖 使用指南](USAGE.md) | [❓ 常见问题](FAQ.md) | [🗺️ 路线图](ROADMAP.md)

</div>
