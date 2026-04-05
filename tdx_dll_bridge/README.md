# TDX DLL 桥接器 - 使用指南

> 通达信与 LOSter AI 智能选股系统的桥接器 (纯 Python 实现，无需编译！)

## 📦 项目结构

```
tdx_dll_bridge/
├── tdx_bridge.py             # 核心桥接器 (纯 Python 实现) ⭐ 推荐使用
├── example_usage.py          # 使用示例
├── test_simulation.py        # 基础模拟测试
├── test_advanced_scenarios.py  # 高级场景测试
├── include/
│   └── tdx_bridge.h          # DLL 头文件 (导出函数声明)
├── src/
│   └── tdx_bridge.cpp        # DLL 主实现 (C++ 可选)
├── build/
│   ├── tdx_bridge.sln        # VS 解决方案
│   └── tdx_bridge.vcxproj    # VS 项目文件
└── README.md                 # 本文档
```

## 🛠️ 快速开始 (纯 Python 版本) ⭐

### 方式 1：直接导入使用

```python
from tdx_bridge import TDXBridge

# 创建并初始化
bridge = TDXBridge()
bridge.initialize()

# 执行 AI 选股
results = []
count = bridge.run_stock_screener(strategy=3, max_results=10, results=results)

for r in results:
    print(f"{r.code} - {r.name}: {r.score}分")

bridge.shutdown()
```

### 方式 2：命令行运行

```bash
# 查看状态
python tdx_bridge.py --status

# 执行选股 (策略 3= 平衡策略)
python tdx_bridge.py --init --screener 3 --max-results 10

# 分析股票
python tdx_bridge.py --init --analyze 300750.SZ

# 运行示例
python example_usage.py
```

---

## 🔨 编译 DLL (可选 - 仅 C++ 开发需要)

### 环境要求

- **Visual Studio 2019+** (需要 C++ 开发组件)
- **Python 3.11+** (64 位)
- **通达信客户端** (可选，用于 TQ 集成)

> 💡 注意：99% 的用户不需要编译 DLL，直接使用 Python 版本即可！

### 编译步骤

1. **配置 Python 路径**
   编辑 `build/tdx_bridge.vcxproj`，修改 Python 路径：
   ```xml
   <PythonHome>C:\Python311</PythonHome>
   ```

2. **打开项目**
   双击 `build/tdx_bridge.sln` 用 Visual Studio 打开

3. **编译**
   - 选择配置：`Release` | `x64`
   - 菜单：生成 → 生成解决方案
   - 输出：`build/x64/Release/tdx_bridge.dll`

4. **验证**
   使用 `dumpbin /exports tdx_bridge.dll` 查看导出函数

## 📡 DLL 导出函数

### 基础函数

| 函数 | 说明 |
|------|------|
| `TDXBridge_GetVersion()` | 获取 DLL 版本 |
| `TDXBridge_GetCopyright()` | 获取版权信息 |
| `TDXBridge_Initialize()` | 初始化桥接器 |
| `TDXBridge_Shutdown()` | 关闭桥接器 |
| `TDXBridge_IsReady()` | 检查是否就绪 |

### 智能选股

| 函数 | 说明 |
|------|------|
| `TDXBridge_RunStockScreener()` | 执行 AI 选股 |
| `TDXBridge_GetStockAnalysis()` | 获取股票分析 |

### 监控告警

| 函数 | 说明 |
|------|------|
| `TDXBridge_SetAlertCondition()` | 设置告警条件 |
| `TDXBridge_RemoveAlertCondition()` | 删除告警条件 |
| `TDXBridge_GetAlerts()` | 获取告警列表 |

### 缓存管理

| 函数 | 说明 |
|------|------|
| `TDXBridge_RefreshCache()` | 刷新缓存 |
| `TDXBridge_GetCacheStats()` | 获取缓存统计 |

### 系统功能

| 函数 | 说明 |
|------|------|
| `TDXBridge_GetHealthStatus()` | 获取健康状态 |
| `TDXBridge_SetLogCallback()` | 设置日志回调 |
| `TDXBridge_SetAlertCallback()` | 设置告警回调 |
| `TDXBridge_ExecutePythonScript()` | 执行 Python 脚本 |

## 🔌 使用示例

### C++ 调用示例

```cpp
#include "tdx_bridge.h"

int main() {
    // 1. 初始化
    TDX_INIT_CONFIG config = {0};
    strcpy(config.python_path, "C:\\Python311\\python.exe");
    strcpy(config.script_path, "C:\\tdx-loster-ai\\src");
    config.log_level = 2;

    int ret = TDXBridge_Initialize(&config);
    if (ret != TDX_SUCCESS) {
        printf("初始化失败\n");
        return -1;
    }

    // 2. 执行选股
    TDX_STOCK_RESULT results[50];
    char error_msg[512];

    int count = TDXBridge_RunStockScreener(
        STRATEGY_BALANCED,    // 平衡策略
        "沪深 A 股",           // 股票池
        50,                   // 最多 50 只
        results,              // 结果数组
        50,                   // 数组容量
        error_msg             // 错误信息
    );

    if (count > 0) {
        printf("选出 %d 只股票:\n", count);
        for (int i = 0; i < count; i++) {
            printf("  %s - 总分：%.2f\n",
                   results[i].code, results[i].score);
        }
    }

    // 3. 关闭
    TDXBridge_Shutdown();
    return 0;
}
```

### C# 调用示例

```csharp
using System;
using System.Runtime.InteropServices;

class Program {
    [DllImport("tdx_bridge.dll")]
    static extern int TDXBridge_Initialize(ref TDX_INIT_CONFIG config);

    [DllImport("tdx_bridge.dll")]
    static extern int TDXBridge_RunStockScreener(
        int strategy, string pool, int maxResults,
        IntPtr results, int maxSize, StringBuilder error);

    [StructLayout(LayoutKind.Sequential)]
    struct TDX_INIT_CONFIG {
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 512)]
        public string python_path;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 512)]
        public string script_path;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 512)]
        public string config_path;
        public int log_level;
        public int enable_cache;
        public int enable_monitor;
    }

    static void Main() {
        var config = new TDX_INIT_CONFIG {
            python_path = @"C:\Python311\python.exe",
            script_path = @"C:\tdx-loster-ai\src",
            log_level = 2
        };

        TDXBridge_Initialize(ref config);

        // 执行选股...
        TDXBridge_Shutdown();
    }
}
```

### Python 调用示例

```python
import ctypes

# 加载 DLL
dll = ctypes.CDLL("tdx_bridge.dll")

# 初始化
config = ctypes.Struct()
config.python_path = b"C:\\Python311\\python.exe"
config.script_path = b"C:\\tdx-loster-ai\\src"
config.log_level = 2

dll.TDXBridge_Initialize(ctypes.byref(config))

# 执行选股
results = (ctypes.Struct * 50)()
count = dll.TDXBridge_RunStockScreener(
    3,  # 平衡策略
    b"沪深 A 股",
    50,
    results,
    50,
    None
)

print(f"选出 {count} 只股票")

dll.TDXBridge_Shutdown()
```

## 🔄 与通达信 TQ 集成

### 安装 TQ 插件

1. **复制文件**
   ```
   复制 tq_integration.py 到:
   D:\Tdx64\PYPlugins\sys\
   ```

2. **配置通达信**
   编辑 `D:\Tdx64\PYPlugins\sys\config.ini`:
   ```ini
   [plugins]
   enable_tq_integration=1
   ```

3. **重启通达信**

### 在通达信中使用

```python
# 在通达信 Python 插件中调用
from tq_integration import get_integration

# 获取集成模块
integration = get_integration()

# 运行 AI 选股
results = integration.run_ai_screener(
    strategy=3,        # 平衡策略
    max_results=50
)

# 显示结果
for stock in results:
    print(f"{stock['code']}: {stock['score']:.2f}分")
```

## 📊 选股策略说明

| 策略 ID | 名称 | 说明 | 风险 |
|--------|------|------|------|
| 0 | 动量策略 | 关注技术面强势股 | 高 |
| 1 | 价值策略 | 关注低估值蓝筹股 | 低 |
| 2 | 成长策略 | 关注高成长股 | 中 |
| 3 | 平衡策略 | 综合平衡配置 | 中 |
| 4 | 自定义 | 用户自定义因子 | - |

## 🔧 故障排查

### 常见问题

**Q: 初始化失败，返回 TDX_ERROR_INIT**
- 检查 Python 路径是否正确
- 确认 Python 版本是 3.11+
- 检查 `bridge_api.py` 能否正常导入

**Q: 选股返回空结果**
- 确认 ML 选股模块已安装依赖
- 检查日志输出
- 尝试增加 `max_results` 参数

**Q: DLL 加载失败**
- 确认是 x64 版本 (通达信 64 位)
- 检查 Visual C++ 运行库已安装
- 使用 Dependency Walker 检查依赖

### 日志位置

DLL 日志输出到:
- Windows 调试控制台 (OutputDebugString)
- 通达信日志目录 (如果配置)

## 📝 许可证

MIT License - 与主项目保持一致

---

**LOSter AI** - 让股票分析更智能！
