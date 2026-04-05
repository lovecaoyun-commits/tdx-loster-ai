# TDX DLL 桥接器 - 架构设计文档

## 设计目标

1. **无缝集成**: 让通达信能够直接调用 AI 智能选股功能
2. **低延迟**: DLL 直接内存调用，避免网络开销
3. **高兼容**: 支持 C++/C#/Python 多种语言调用
4. **可扩展**: 插件化设计，易于添加新功能

## 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                        应用层 (Application)                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │  通达信客户端 │  │  第三方应用  │  │  自定义工具  │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
└─────────┼────────────────┼────────────────┼─────────────────┘
          │                │                │
          └────────────────┴────────────────┘
                           │
                    ┌──────▼──────┐
                    │  DLL 接口层  │
                    │ (C API)     │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │ Python C API│
                    └──────┬──────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
    ┌─────▼─────┐   ┌─────▼─────┐   ┌─────▼─────┐
    │ 选股模块  │   │ 缓存模块  │   │ 监控模块  │
    │ (ML)      │   │ (Cache)   │   │ (Monitor) │
    └───────────┘   └───────────┘   └───────────┘
```

## 模块划分

### 1. DLL 接口层 (C++)

**文件**: `src/tdx_bridge.cpp`, `include/tdx_bridge.h`

**职责**:
- 提供 C 语言风格的导出函数
- 参数验证和类型转换
- 调用 Python C API
- 内存管理

**关键函数**:
```cpp
// 初始化/关闭
TDXBridge_Initialize()
TDXBridge_Shutdown()
TDXBridge_IsReady()

// 业务功能
TDXBridge_RunStockScreener()
TDXBridge_GetStockAnalysis()
TDXBridge_SetAlertCondition()

// 工具函数
TDXBridge_GetHealthStatus()
TDXBridge_GetCacheStats()
```

### 2. Python 接口层

**文件**: `src/bridge_api.py`

**职责**:
- 封装 ML 选股、缓存、监控模块
- 提供 Python 函数给 DLL 调用
- 数据格式转换
- 异常处理

**关键函数**:
```python
screen_stocks(strategy, pool, max_results) -> List[Tuple]
analyze_stock(code) -> Dict
set_alert(code, type, condition, level) -> bool
get_cache_stats() -> Dict
```

### 3. TQ 集成层

**文件**: `src/tq_integration.py`

**职责**:
- 与通达信 TQ API 集成
- 获取 TDX 股票池和行情
- 同步告警信息
- 提供插件入口

**关键类**:
```python
class TQIntegration:
    def get_tdx_stocks(block_name) -> List[str]
    def get_tdx_quotes(codes) -> Dict
    def run_ai_screener(strategy, pool) -> List[Dict]
    def analyze_tdx_stock(code) -> Dict
```

### 4. 核心业务模块

**已有模块** (无需修改):
- `ml_stock_selector.py` - ML 智能选股
- `distributed_cache.py` - 分布式缓存
- `stock_monitor.py` - 实盘监控

## 数据流设计

### 选股流程

```
[通达信]
    │
    │ 1. TDXBridge_RunStockScreener(strategy=3, pool="沪深 A 股", max=50)
    ▼
[DLL 接口层]
    │
    │ 2. PyImport_ImportModule("bridge_api")
    │ 3. PyObject_CallObject(screen_stocks, args)
    ▼
[Python 接口层]
    │
    │ 4. MLStockSelector.screen_stocks(Strategy.BALANCED, "沪深 A 股", 50)
    ▼
[ML 选股模块]
    │
    │ 5. 获取股票池 → 计算因子 → 综合评分 → 排序
    │
    ▼
[Python 接口层]
    │
    │ 6. 转换为 [(code, score, tech, fund, flow, sentiment), ...]
    ▼
[DLL 接口层]
    │
    │ 7. 填充 TDX_STOCK_RESULT 数组
    ▼
[通达信]
    │
    │ 8. 显示选股结果
```

### 告警流程

```
[通达信]
    │
    │ 1. TDXBridge_SetAlertCondition("600519.SH", type=1, ">=1800", level=1)
    ▼
[DLL 接口层]
    │
    │ 2. PyObject_CallObject(set_alert, args)
    ▼
[Python 接口层]
    │
    │ 3. StockMonitor.add_alert_condition("600519.SH", "price", ">=1800", "WARNING")
    ▼
[监控模块]
    │
    │ 4. 实时监控股价
    │ 5. 触发条件时生成告警
    │
    ▼
[Python 接口层]
    │
    │ 6. 回调通知 (可选 QQ 推送)
    ▼
[DLL 接口层]
    │
    │ 7. TDXBridge_SetAlertCallback() 回调
    ▼
[通达信]
    │
    │ 8. 弹窗显示告警
```

## 内存管理

### 结构体定义

```c
// 选股结果 (64 字节)
typedef struct {
    char code[16];      // 股票代码
    double score;       // 综合评分
    double tech_score;  // 技术面得分
    double fund_score;  // 基本面得分
    double flow_score;  // 资金流得分
    double sentiment_score; // 情绪面得分
    int rank;           // 排名
} TDX_STOCK_RESULT;
```

### 内存分配策略

1. **调用方分配**: 结果数组由调用方分配，DLL 填充
2. **固定大小缓冲区**: 避免动态内存分配
3. **字符串复制**: 使用 strncpy 防止溢出

```cpp
// 示例
TDX_STOCK_RESULT results[50];  // 调用方分配
int count = TDXBridge_RunStockScreener(
    ...,
    results,      // 传入指针
    50,           // 数组容量
    ...
);
```

## 错误处理

### 错误码设计

```cpp
#define TDX_SUCCESS           0    // 成功
#define TDX_ERROR_INIT        -1   // 初始化失败
#define TDX_ERROR_PARAM       -2   // 参数错误
#define TDX_ERROR_MEMORY      -3   // 内存不足
#define TDX_ERROR_TIMEOUT     -4   // 超时
#define TDX_ERROR_NOT_READY   -5   // 未准备好
#define TDX_ERROR_PYTHON      -6   // Python 调用失败
```

### 错误信息传递

```cpp
// 双通道错误处理
char error_msg[512];
int count = TDXBridge_RunStockScreener(
    ...,
    error_msg  // 错误信息缓冲区
);

if (count < 0) {
    // 1. 通过返回值判断
    // 2. 通过 error_msg 获取详情
    printf("错误：%s\n", error_msg);
}
```

### Python 异常转换

```cpp
const char* PythonExceptionToString() {
    static char error_msg[MAX_ERROR_LEN];

    PyObject *exc_type, *exc_value, *exc_traceback;
    PyErr_Fetch(&exc_type, &exc_value, &exc_traceback);

    if (exc_value) {
        PyObject* str_obj = PyObject_Str(exc_value);
        strncpy(error_msg, PyUnicode_AsUTF8(str_obj), ...);
        Py_DECREF(str_obj);
    }

    return error_msg;
}
```

## 并发安全

### 全局状态保护

```cpp
// 使用临界区保护全局 Python 对象
static CRITICAL_SECTION g_cs;

TDXBridge_RunStockScreener(...) {
    EnterCriticalSection(&g_cs);

    // Python GIL 已持有，安全调用
    PyObject* pResult = PyObject_CallObject(...);

    LeaveCriticalSection(&g_cs);
    return count;
}
```

### Python GIL 管理

```cpp
// 确保 Python 调用持有 GIL
PyGILState_STATE gstate;
gstate = PyGILState_Ensure();

// 调用 Python API
PyObject* pResult = PyObject_CallObject(...);

PyGILState_Release(gstate);
```

## 扩展点设计

### 添加新的导出函数

1. **头文件声明** (`include/tdx_bridge.h`):
```cpp
TDX_BRIDGE_API int TDXBridge_NewFeature(
    const char* param,
    char* result_buffer,
    int buffer_size
);
```

2. **实现函数** (`src/tdx_bridge.cpp`):
```cpp
TDX_BRIDGE_API int TDXBridge_NewFeature(...) {
    // 参数验证
    if (!param || !result_buffer) return TDX_ERROR_PARAM;

    // 调用 Python
    PyObject* pFunc = PyObject_GetAttrString(g_pModule, "new_feature");
    PyObject* pResult = PyObject_CallObject(pFunc, args);

    // 转换结果
    strncpy(result_buffer, PyUnicode_AsUTF8(pResult), buffer_size);

    return TDX_SUCCESS;
}
```

3. **Python 实现** (`src/bridge_api.py`):
```python
def new_feature(param: str) -> str:
    """新功能实现"""
    result = process(param)
    return result
```

### 添加新的数据结构

```cpp
// 在头文件中定义
typedef struct {
    char code[MAX_STOCK_CODE_LEN];
    double pe_ttm;
    double pb;
    double roe;
    // ... 更多字段
} TDX_FUNDAMENTAL_DATA;

// 添加对应的导出函数
TDX_BRIDGE_API int TDXBridge_GetFundamentals(
    const char* stock_code,
    LP_TDX_FUNDAMENTAL_DATA data
);
```

## 性能优化

### 1. Python 对象缓存

```cpp
// 初始化时缓存 Python 函数对象
static PyObject* g_pFuncScreen = nullptr;

// 初始化时
g_pFuncScreen = PyObject_GetAttrString(g_pModule, "screen_stocks");
Py_INCREF(g_pFuncScreen);  // 增加引用

// 使用时直接调用 (无需查找)
PyObject* pResult = PyObject_CallObject(g_pFuncScreen, args);
```

### 2. 批量处理

```cpp
// 批量获取股票数据 (一次调用处理多只股票)
TDXBridge_GetBatchQuotes(
    const char** stock_codes,
    int count,
    LP_TDX_QUOTE_DATA quotes
);
```

### 3. 异步回调

```cpp
// 设置异步回调，避免阻塞主线程
TDXBridge_SetAlertCallback([](LP_TDX_ALERT_INFO alert) {
    // 在新线程处理告警
    PostMessage(hWnd, WM_ALERT, 0, (LPARAM)alert);
});
```

## 安全考虑

### 1. 输入验证

```cpp
if (!stock_code || strlen(stock_code) == 0) {
    SetError("股票代码不能为空");
    return TDX_ERROR_PARAM;
}

if (max_results < 0 || max_results > MAX_STOCK_LIST_SIZE) {
    SetError("无效的 max_results 参数");
    return TDX_ERROR_PARAM;
}
```

### 2. 缓冲区保护

```cpp
// 总是使用带长度限制的函数
strncpy(dest, src, sizeof(dest) - 1);
dest[sizeof(dest) - 1] = '\0';

snprintf(buffer, buffer_size, "format", ...);
```

### 3. 路径安全

```cpp
// 验证 Python 脚本路径
if (!IsValidPath(config->script_path)) {
    SetError("无效的脚本路径");
    return TDX_ERROR_PARAM;
}

// 防止路径遍历攻击
if (strstr(script_path, "..")) {
    SetError("非法路径");
    return TDX_ERROR_PARAM;
}
```

## 测试策略

### 单元测试

```cpp
TEST(TDXBridgeTest, Initialize) {
    TDX_INIT_CONFIG config = {0};
    config.log_level = 2;

    EXPECT_EQ(TDXBridge_Initialize(&config), TDX_SUCCESS);
    EXPECT_EQ(TDXBridge_IsReady(), 1);

    TDXBridge_Shutdown();
}

TEST(TDXBridgeTest, StockScreener) {
    TDX_STOCK_RESULT results[50];
    int count = TDXBridge_RunStockScreener(
        STRATEGY_BALANCED, "沪深 A 股", 50,
        results, 50, nullptr
    );

    EXPECT_GT(count, 0);
    EXPECT_LT(count, 50);
    EXPECT_NE(results[0].code[0], '\0');
}
```

### 集成测试

```python
# test_integration.py
def test_tq_integration():
    integration = get_integration()
    integration.initialize()

    results = integration.run_ai_screener(max_results=10)
    assert len(results) > 0
    assert 'code' in results[0]
    assert 'score' in results[0]

    integration.shutdown()
```

---

**版本**: 1.0.0
**更新日期**: 2026-03-22
**维护者**: LOSter AI Team
