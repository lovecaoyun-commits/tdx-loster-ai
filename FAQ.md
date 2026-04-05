# 常见问题解答 (FAQ)

## 安装和配置

### Q: 安装依赖时出错怎么办？

A: 请确保：
1. 使用 Python 3.11 或更高版本
2. 使用 pip 的国内镜像：`pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple`
3. 检查网络连接是否正常

### Q: 通达信路径不是 D:/Tdx64 怎么办？

A: 编辑 `config.yaml` 文件，修改以下配置：
```yaml
tdx:
  install_path: "你的通达信路径"
```

### Q: 启动服务时报"模块未找到"错误？

A: 确保已安装所有依赖：
```bash
pip install -r requirements.txt
```

如果问题依旧，尝试重新安装通达信 Python 插件。

## 使用问题

### Q: 查询行情时返回空数据？

A: 可能原因：
1. 通达信客户端未启动或未登录
2. 股票代码格式错误（应该是 600519.SH 格式）
3. 网络问题导致无法连接通达信服务器

解决方法：
1. 启动通达信客户端并登录
2. 检查股票代码格式
3. 等待网络恢复后重试

### Q: K 线数据获取超时？

A: 这是正常现象，特别是获取大量数据时。建议：
1. 减少 count 参数值
2. 缩小时间范围
3. 避免在交易高峰时段获取大量数据

### Q: 如何获取实时行情推送？

A: 使用 WebSocket 接口：
```python
import websocket
import json

ws = websocket.WebSocket()
ws.connect("ws://localhost:8000/ws/quote")
ws.send(json.dumps({"stock_code": "600519.SH"}))
response = ws.recv()
print(response)
```

## 开发相关

### Q: 如何添加自定义指标？

A: 在 `src/tdx_connector.py` 中添加新方法：
```python
def get_custom_indicator(self, stock_code: str, indicator: str) -> dict:
    """获取自定义指标"""
    # 实现你的指标逻辑
    pass
```

然后在 `src/agent_server.py` 中添加对应的 API 路由。

### Q: 如何修改 SKILL 的触发词？

A: 编辑 `skills/tdx-los/SKILL.md`，在 `triggers` 数组中添加或修改触发词。

### Q: 能否同时连接多个通达信客户端？

A: 当前版本不支持。每个客户端需要独立的配置和端口。

## 性能优化

### Q: 如何提高数据获取速度？

A: 建议：
1. 使用批量查询而非单个查询
2. 启用数据缓存
3. 使用更快的网络连接
4. 避免在交易时段频繁刷新

### Q: 内存占用过高怎么办？

A: 可能原因和解决方法：
1. 获取数据量过大：减少 count 参数
2. 未正确释放资源：确保调用 close() 方法
3. 缓存过多：定期清理缓存

## 错误处理

### Q: 遇到 "TPythClient 初始化失败"？

A: 检查：
1. 通达信客户端是否正在运行
2. TPythClient.dll 文件是否存在
3. 权限问题（尝试以管理员身份运行）

### Q: 数据格式解析错误？

A: 通常是数据格式变化导致。检查：
1. 通达信版本是否过旧
2. 更新 tqcenter.py 到最新版本
3. 查看错误日志获取详细信息

## 集成相关

### Q: 如何与现有的量化系统集成？

A: 可以通过以下方式：
1. 使用 REST API 接口
2. 直接导入 Python 模块
3. 使用 WebSocket 实时推送

示例：
```python
from src.tdx_connector import get_connector

connector = get_connector()
data = connector.get_market_data(...)
# 将数据传入你的量化系统
```

### Q: 能否在其他编程语言中使用？

A: 可以，通过 HTTP API 调用：
```bash
# Python
requests.post('http://localhost:8000/api/quote', json={...})

# JavaScript
fetch('http://localhost:8000/api/quote', {
    method: 'POST',
    body: JSON.stringify({...})
})

# 任何支持 HTTP 的语言都可以
```

## 其他问题

### Q: 支持哪些市场？

A: 目前支持：
- A 股 (上海、深圳、北京)
- 港股
- 美股
- 期货
- 基金 (部分类型)

### Q: 数据更新频率是多少？

A:
- 实时行情：3 秒刷新
- K 线数据：请求时实时获取
- 缓存数据：5 分钟刷新

### Q: 有使用限制吗？

A:
- 仅限个人学习和研究使用
- 不得用于商业用途
- 遵守通达信的使用条款

## 获取帮助

如果以上 FAQ 没有解决你的问题：

1. 查看项目文档 (README.md, USAGE.md)
2. 在 GitHub Issues 中提问
3. 查看错误日志获取更多信息
4. 联系维护者

---

**最后更新**: 2026-03-18
