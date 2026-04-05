# 发布说明

## v1.0.0 - 2026-03-18

### 新增功能

- 🎉 初始版本发布
- 📈 实时行情查询支持（A 股、港股、美股、期货）
- 📊 K 线数据获取（多种周期、复权处理）
- 📋 股票信息查询（基础信息、财务数据）
- ⚠️ 价格预警功能
- 🤖 LOSter AI Skill 集成
- 🔌 FastAPI REST API
- 🔌 WebSocket 实时推送

### 技术特性

- 基于通达信 Python API (TPythClient.dll)
- 异步 HTTP 服务 (FastAPI + Uvicorn)
- 完善的错误处理和日志记录
- 详细的 API 文档和使用指南

### 组件

| 组件 | 描述 |
|------|------|
| `src/tdx_connector.py` | 通达信数据连接器 |
| `src/agent_server.py` | FastAPI 服务 |
| `skills/tdx-los/` | LOSter AI Skill |
| `tests/` | 集成测试 |

### 使用示例

```bash
# 启动服务
python -m src.agent_server

# 查询行情
curl -X POST http://localhost:8000/api/quote \
  -H "Content-Type: application/json" \
  -d '{"stock_code": "600519.SH"}'
```

### 依赖

- Python 3.11+
- 通达信客户端 (D:/Tdx64/)
- FastAPI >= 0.104.0
- 其他依赖见 requirements.txt

### 已知问题

- 需要在通达信客户端登录后使用
- 部分功能依赖通达信服务器状态

### 后续计划

- [ ] 增加更多技术指标支持
- [ ] 添加量化策略回测
- [ ] 支持更多市场数据
- [ ] 优化 WebSocket 推送性能

### 贡献者

- LobsterAI Team

### 许可证

MIT License
