# TDX DLL 桥接器 - 快速入门

## 5 分钟快速开始

### 步骤 1: 编译 DLL (已有可跳过)

如果不想自己编译，可以使用预编译版本 (如有)。

```bash
# 使用 VS 命令行编译
cd tdx_dll_bridge\build
msbuild tdx_bridge.sln /p:Configuration=Release /p:Platform=x64
```

### 步骤 2: 放置 DLL

将编译好的 `tdx_bridge.dll` 放到以下位置之一：

```
选项 1: 通达信插件目录
  D:\Tdx64\PYPlugins\sys\tdx_bridge.dll

选项 2: 项目目录
  C:\tdx-loster-ai\src\tdx_bridge.dll
```

### 步骤 3: 测试连接

```python
# test_dll.py
import ctypes
import os

# 加载 DLL
dll_path = os.path.join(os.path.dirname(__file__), "tdx_bridge.dll")
bridge = ctypes.CDLL(dll_path)

# 获取版本
version = bridge.TDXBridge_GetVersion()
print(f"DLL 版本：{version.decode()}")

# 初始化
class InitConfig(ctypes.Structure):
    _fields_ = [
        ("python_path", ctypes.c_char * 512),
        ("script_path", ctypes.c_char * 512),
        ("config_path", ctypes.c_char * 512),
        ("log_level", ctypes.c_int),
        ("enable_cache", ctypes.c_int),
        ("enable_monitor", ctypes.c_int),
    ]

config = InitConfig()
config.python_path = b"C:\\Python311\\python.exe"
config.script_path = b"C:\\tdx-loster-ai\\src"
config.log_level = 2

ret = bridge.TDXBridge_Initialize(ctypes.byref(config))
print(f"初始化：{'成功' if ret == 0 else '失败'}")

# 检查状态
ready = bridge.TDXBridge_IsReady()
print(f"就绪状态：{ready}")

# 关闭
bridge.TDXBridge_Shutdown()
print("测试完成!")
```

运行测试：
```bash
python test_dll.py
```

## 与现有模块集成

### 在 ml_stock_selector 中使用

```python
# 无需修改现有代码
# DLL 桥接器会自动调用 ml_stock_selector 模块

from ml_stock_selector import MLStockSelector, Strategy

selector = MLStockSelector()
results = selector.screen_stocks(
    strategy=Strategy.BALANCED,
    max_results=50
)

# DLL 会直接调用这个函数
```

### 在 distributed_cache 中使用

```python
from distributed_cache import CacheManager

cache = CacheManager(backend="memory")  # 或 "redis"

# DLL 可以调用缓存刷新
cache.refresh_cache()
stats = cache.get_stats()
```

### 在 stock_monitor 中使用

```python
from stock_monitor import StockMonitor, AlertLevel

monitor = StockMonitor()

# 添加告警条件
monitor.add_alert_condition(
    stock_code="600519.SH",
    alert_type="price",
    condition=">=1800",
    level="WARNING"
)

# DLL 可以调用监控功能
alerts = monitor.get_recent_alerts()
```

## 架构数据流

```
┌─────────────────────────────────────────────────────────────┐
│                      通达信客户端 (TDX)                       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              Python 插件 (tqcenter)                    │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │        tq_integration.py (TQ 集成模块)           │  │  │
│  │  └───────────────────┬─────────────────────────────┘  │  │
│  └──────────────────────┼────────────────────────────────┘  │
└─────────────────────────┼────────────────────────────────────┘
                          │ RPC 调用
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    tdx_bridge.dll (桥接层)                   │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  C++ 导出函数 (TDXBridge_*)                            │  │
│  │  - 参数验证/类型转换                                    │  │
│  │  - Python C API 调用                                   │  │
│  └───────────────────┬─────────────────────────────────┘  │  │
│  ┌───────────────────┴─────────────────────────────────┐  │  │
│  │        bridge_api.py (Python 接口层)                 │  │  │
│  │  - screen_stocks()                                   │  │  │
│  │  - set_alert()                                       │  │  │
│  │  - get_cache_stats()                                 │  │  │
│  └───────────────────┬─────────────────────────────────┘  │  │
└─────────────────────────┼────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
        ▼                 ▼                 ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│ml_stock_      │ │distributed_   │ │stock_         │
│selector.py    │ │cache.py       │ │monitor.py     │
│               │ │               │ │               │
│- 多因子模型   │ │- 内存缓存     │ │- 价格监控     │
│- ML 预测      │ │- Redis 缓存    │ │- 告警推送     │
│- 综合评分     │ │- 统计分析     │ │- QQ 通知      │
└───────────────┘ └───────────────┘ └───────────────┘
```

## 典型使用场景

### 场景 1: 盘中实时选股

```
1. 通达信触发选股 (F7 或自定义按钮)
   ↓
2. 调用 TDXBridge_RunStockScreener()
   ↓
3. AI 分析所有股票
   ↓
4. 返回 TOP50 股票列表
   ↓
5. 在通达信界面显示结果
```

### 场景 2: 个股深度分析

```
1. 用户在通达信选中某股票
   ↓
2. 右键菜单"AI 分析"
   ↓
3. 调用 TDXBridge_GetStockAnalysis()
   ↓
4. 返回综合分析报告
   ↓
5. 弹窗显示分析结果
```

### 场景 3: 智能预警

```
1. 用户设置预警条件
   ↓
2. 调用 TDXBridge_SetAlertCondition()
   ↓
3. 监控器实时监控股价
   ↓
4. 触发条件时推送告警
   ↓
5. 通达信弹窗 + QQ 通知
```

## 性能指标

| 指标 | 目标值 | 实测值 |
|------|--------|--------|
| 选股响应时间 | < 3 秒 | - |
| 单个股分析 | < 1 秒 | - |
| 告警延迟 | < 500ms | - |
| 缓存命中率 | > 80% | - |
| 并发支持 | > 100 QPS | - |

## 下一步

- [ ] 编译并测试 DLL
- [ ] 集成到通达信
- [ ] 配置选股策略
- [ ] 设置监控告警
- [ ] 优化性能参数

---

需要帮助？查看完整文档 [README.md](README.md)
