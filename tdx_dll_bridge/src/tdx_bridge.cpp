/**
 * 通达信 DLL 桥接器 - 主实现文件
 * TDX LOSter AI Bridge - 通达信与 AI 智能选股系统桥接器
 *
 * 编译说明:
 * - 使用 Visual Studio 2019+ 编译
 * - 需要 Python 3.11+ 开发库
 * - 输出：tdx_bridge.dll
 */

#include "../include/tdx_bridge.h"
#include <iostream>
#include <string>
#include <vector>
#include <cstring>
#include <sstream>

// Python C API 头文件
#include <Python.h>

// ==================== 全局变量 ====================

static bool g_initialized = false;
static PyObject* g_pModuleScreener = nullptr;
static PyObject* g_pModuleMonitor = nullptr;
static PyObject* g_pModuleCache = nullptr;
static PyObject* g_pFuncScreen = nullptr;
static PyObject* g_pFuncAnalyze = nullptr;
static PyObject* g_pFuncSetAlert = nullptr;
static PyObject* g_pFuncGetAlerts = nullptr;
static PyObject* g_pFuncRefreshCache = nullptr;
static PyObject* g_pFuncGetCacheStats = nullptr;

static void (*g_logCallback)(int level, const char* message) = nullptr;
static void (*g_alertCallback)(LP_TDX_ALERT_INFO alert) = nullptr;

static char g_version[] = "1.0.0";
static char g_copyright[] = "Copyright (C) 2026 LOSter AI. All rights reserved.";
static char g_errorBuffer[MAX_ERROR_LEN] = {0};

// ==================== 内部辅助函数 ====================

/**
 * 记录日志
 */
static void LogMessage(int level, const char* format, ...) {
    char buffer[MAX_MESSAGE_LEN];
    va_list args;
    va_start(args, format);
    vsnprintf(buffer, sizeof(buffer), format, args);
    va_end(args);

    // 输出到调试控制台
    OutputDebugStringA(buffer);
    OutputDebugStringA("\n");

    // 调用回调
    if (g_logCallback) {
        g_logCallback(level, buffer);
    }
}

/**
 * 设置错误信息
 */
static void SetError(const char* error) {
    strncpy(g_errorBuffer, error, sizeof(g_errorBuffer) - 1);
    g_errorBuffer[sizeof(g_errorBuffer) - 1] = '\0';
    LogMessage(1, "Error: %s", g_errorBuffer);
}

/**
 * 清空错误信息
 */
static void ClearError() {
    g_errorBuffer[0] = '\0';
}

/**
 * 初始化 Python 环境
 */
static bool InitializePython(LP_TDX_INIT_CONFIG config) {
    LogMessage(2, "正在初始化 Python 环境...");

    // 设置 Python 路径
    if (config && config->python_path[0]) {
        Py_SetPath(Py_DecodeLocale(config->python_path, nullptr));
        LogMessage(2, "Python 路径：%s", config->python_path);
    }

    // 初始化 Python
    Py_Initialize();

    if (!Py_IsInitialized()) {
        SetError("Python 初始化失败");
        return false;
    }

    // 添加脚本路径到 sys.path
    if (config && config->script_path[0]) {
        char script_dir[512];
        strncpy(script_dir, config->script_path, sizeof(script_dir) - 1);

        // 获取目录部分
        char* last_slash = strrchr(script_dir, '/');
        if (!last_slash) last_slash = strrchr(script_dir, '\\');
        if (last_slash) *last_slash = '\0';

        PyObject* sys_path = PySys_GetObject("path");
        if (sys_path) {
            PyObject* path_obj = PyUnicode_FromString(script_dir);
            PyList_Insert(sys_path, 0, path_obj);
            Py_DECREF(path_obj);
            LogMessage(2, "已添加脚本路径：%s", script_dir);
        }
    }

    LogMessage(2, "Python 初始化成功");
    return true;
}

/**
 * 关闭 Python 环境
 */
static void ShutdownPython() {
    LogMessage(2, "正在关闭 Python 环境...");

    // 清理 Python 对象引用
    Py_XDECREF(g_pFuncScreen);
    Py_XDECREF(g_pFuncAnalyze);
    Py_XDECREF(g_pFuncSetAlert);
    Py_XDECREF(g_pFuncGetAlerts);
    Py_XDECREF(g_pFuncRefreshCache);
    Py_XDECREF(g_pFuncGetCacheStats);
    Py_XDECREF(g_pModuleScreener);
    Py_XDECREF(g_pModuleMonitor);
    Py_XDECREF(g_pModuleCache);

    g_pFuncScreen = nullptr;
    g_pFuncAnalyze = nullptr;
    g_pFuncSetAlert = nullptr;
    g_pFuncGetAlerts = nullptr;
    g_pFuncRefreshCache = nullptr;
    g_pFuncGetCacheStats = nullptr;
    g_pModuleScreener = nullptr;
    g_pModuleMonitor = nullptr;
    g_pModuleCache = nullptr;

    if (Py_IsInitialized()) {
        Py_Finalize();
    }

    LogMessage(2, "Python 环境已关闭");
}

/**
 * 加载 Python 模块
 */
static bool LoadPythonModules() {
    LogMessage(2, "正在加载 Python 模块...");

    // 导入 ML 选股模块
    g_pModuleScreener = PyImport_ImportModule("ml_stock_selector");
    if (!g_pModuleScreener) {
        PyErr_Print();
        LogMessage(1, "警告：无法导入 ml_stock_selector 模块");
        // 不返回失败，允许部分功能可用
    } else {
        g_pFuncScreen = PyObject_GetAttrString(g_pModuleScreener, "screen_stocks");
        if (!g_pFuncScreen || !PyCallable_Check(g_pFuncScreen)) {
            Py_XDECREF(g_pFuncScreen);
            g_pFuncScreen = nullptr;
            LogMessage(1, "警告：screen_stocks 函数不可用");
        }
    }

    // 导入监控模块
    g_pModuleMonitor = PyImport_ImportModule("stock_monitor");
    if (!g_pModuleMonitor) {
        PyErr_Print();
        LogMessage(1, "警告：无法导入 stock_monitor 模块");
    } else {
        g_pFuncSetAlert = PyObject_GetAttrString(g_pModuleMonitor, "set_alert");
        g_pFuncGetAlerts = PyObject_GetAttrString(g_pModuleMonitor, "get_alerts");
    }

    // 导入缓存模块
    g_pModuleCache = PyImport_ImportModule("distributed_cache");
    if (!g_pModuleCache) {
        PyErr_Print();
        LogMessage(1, "警告：无法导入 distributed_cache 模块");
    } else {
        g_pFuncRefreshCache = PyObject_GetAttrString(g_pModuleCache, "refresh_cache");
        g_pFuncGetCacheStats = PyObject_GetAttrString(g_pModuleCache, "get_stats");
    }

    LogMessage(2, "Python 模块加载完成");
    return true;
}

/**
 * 将 Python 异常转换为错误字符串
 */
static const char* PythonExceptionToString() {
    static char error_msg[MAX_ERROR_LEN];

    PyObject *exc_type, *exc_value, *exc_traceback;
    PyErr_Fetch(&exc_type, &exc_value, &exc_traceback);

    if (exc_value) {
        PyObject* str_obj = PyObject_Str(exc_value);
        if (str_obj) {
            const char* str = PyUnicode_AsUTF8(str_obj);
            strncpy(error_msg, str ? str : "Unknown error", sizeof(error_msg) - 1);
            Py_DECREF(str_obj);
        } else {
            strncpy(error_msg, "Unknown exception", sizeof(error_msg) - 1);
        }
        Py_DECREF(exc_value);
    } else {
        strncpy(error_msg, "Unknown exception", sizeof(error_msg) - 1);
    }

    if (exc_type) Py_DECREF(exc_type);
    if (exc_traceback) Py_DECREF(exc_traceback);

    return error_msg;
}

// ==================== DLL 导出函数实现 ====================

TDX_BRIDGE_API const char* TDXBridge_GetVersion() {
    return g_version;
}

TDX_BRIDGE_API const char* TDXBridge_GetCopyright() {
    return g_copyright;
}

TDX_BRIDGE_API int TDXBridge_Initialize(LP_TDX_INIT_CONFIG config) {
    ClearError();
    LogMessage(2, "========== TDX Bridge 初始化开始 ==========");

    if (g_initialized) {
        LogMessage(2, "桥接器已初始化");
        return TDX_SUCCESS;
    }

    // 初始化 Python
    if (!InitializePython(config)) {
        return TDX_ERROR_INIT;
    }

    // 加载 Python 模块
    if (!LoadPythonModules()) {
        ShutdownPython();
        return TDX_ERROR_INIT;
    }

    g_initialized = true;
    LogMessage(2, "========== TDX Bridge 初始化完成 ==========");
    return TDX_SUCCESS;
}

TDX_BRIDGE_API int TDXBridge_Shutdown() {
    LogMessage(2, "========== TDX Bridge 关闭开始 ==========");

    if (!g_initialized) {
        return TDX_SUCCESS;
    }

    ShutdownPython();
    g_initialized = false;

    LogMessage(2, "========== TDX Bridge 已关闭 ==========");
    return TDX_SUCCESS;
}

TDX_BRIDGE_API int TDXBridge_IsReady() {
    return g_initialized ? 1 : 0;
}

TDX_BRIDGE_API int TDXBridge_RunStockScreener(
    int strategy,
    const char* stock_pool,
    int max_results,
    LP_TDX_STOCK_RESULT results,
    int max_size,
    char* error_msg
) {
    ClearError();

    if (!g_initialized) {
        SetError("桥接器未初始化");
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_NOT_READY;
    }

    if (!results || max_size <= 0) {
        SetError("无效的 result 参数");
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_PARAM;
    }

    if (!g_pFuncScreen) {
        SetError("选股功能不可用");
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_PYTHON;
    }

    LogMessage(2, "执行智能选股：策略=%d, 股票池=%s, 最大结果=%d",
               strategy, stock_pool ? stock_pool : "默认", max_results);

    // 构建 Python 函数参数
    PyObject* pArgs = PyTuple_New(3);
    if (!pArgs) {
        SetError("无法创建参数元组");
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_MEMORY;
    }

    PyTuple_SetItem(pArgs, 0, PyLong_FromLong(strategy));
    PyTuple_SetItem(pArgs, 1, PyUnicode_FromString(stock_pool ? stock_pool : ""));
    PyTuple_SetItem(pArgs, 2, PyLong_FromLong(max_results));

    // 调用 Python 函数
    PyObject* pResult = PyObject_CallObject(g_pFuncScreen, pArgs);
    Py_DECREF(pArgs);

    if (!pResult) {
        const char* py_error = PythonExceptionToString();
        SetError(py_error);
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_PYTHON;
    }

    // 解析返回结果 (假设返回 [(code, score, tech, fund, flow, sentiment), ...])
    int count = 0;
    if (PyList_Check(pResult)) {
        Py_ssize_t list_size = PyList_Size(pResult);

        for (Py_ssize_t i = 0; i < list_size && count < max_size; i++) {
            PyObject* item = PyList_GetItem(pResult, i);
            if (PyTuple_Check(item) && PyTuple_Size(item) >= 6) {
                PyObject *pCode, *pScore, *pTech, *pFund, *pFlow, *pSentiment;

                pCode = PyTuple_GetItem(item, 0);
                pScore = PyTuple_GetItem(item, 1);
                pTech = PyTuple_GetItem(item, 2);
                pFund = PyTuple_GetItem(item, 3);
                pFlow = PyTuple_GetItem(item, 4);
                pSentiment = PyTuple_GetItem(item, 5);

                strncpy(results[count].code, PyUnicode_AsUTF8(pCode), MAX_STOCK_CODE_LEN - 1);
                results[count].score = PyFloat_AsDouble(pScore);
                results[count].tech_score = PyFloat_AsDouble(pTech);
                results[count].fund_score = PyFloat_AsDouble(pFund);
                results[count].flow_score = PyFloat_AsDouble(pFlow);
                results[count].sentiment_score = PyFloat_AsDouble(pSentiment);
                results[count].rank = i + 1;

                count++;
            }
        }
    }

    Py_DECREF(pResult);

    LogMessage(2, "选股完成：选出 %d 只股票", count);
    return count;
}

TDX_BRIDGE_API int TDXBridge_GetStockAnalysis(
    const char* stock_code,
    char* report_buffer,
    int buffer_size
) {
    ClearError();

    if (!g_initialized) {
        SetError("桥接器未初始化");
        return TDX_ERROR_NOT_READY;
    }

    if (!stock_code || !report_buffer || buffer_size <= 0) {
        SetError("无效参数");
        return TDX_ERROR_PARAM;
    }

    // TODO: 实现股票分析功能
    // 目前返回占位报告
    snprintf(report_buffer, buffer_size,
        "{\"code\": \"%s\", \"analysis\": \"分析功能开发中...\"}", stock_code);

    return TDX_SUCCESS;
}

TDX_BRIDGE_API int TDXBridge_SetAlertCondition(
    const char* stock_code,
    int alert_type,
    const char* condition,
    int alert_level
) {
    ClearError();

    if (!g_initialized) {
        SetError("桥接器未初始化");
        return TDX_ERROR_NOT_READY;
    }

    if (!stock_code || !condition) {
        SetError("无效参数");
        return TDX_ERROR_PARAM;
    }

    LogMessage(2, "设置告警：股票=%s, 类型=%d, 条件=%s, 级别=%d",
               stock_code, alert_type, condition, alert_level);

    // TODO: 实现告警设置功能
    return TDX_SUCCESS;
}

TDX_BRIDGE_API int TDXBridge_RemoveAlertCondition(
    const char* stock_code,
    int alert_id
) {
    ClearError();

    if (!g_initialized) {
        SetError("桥接器未初始化");
        return TDX_ERROR_NOT_READY;
    }

    if (!stock_code) {
        SetError("无效参数");
        return TDX_ERROR_PARAM;
    }

    LogMessage(2, "删除告警：股票=%s, ID=%d", stock_code, alert_id);

    // TODO: 实现告警删除功能
    return TDX_SUCCESS;
}

TDX_BRIDGE_API int TDXBridge_GetAlerts(
    char* alert_buffer,
    int buffer_size
) {
    ClearError();

    if (!g_initialized) {
        SetError("桥接器未初始化");
        return TDX_ERROR_NOT_READY;
    }

    if (!alert_buffer || buffer_size <= 0) {
        SetError("无效参数");
        return TDX_ERROR_PARAM;
    }

    // 返回空告警列表
    snprintf(alert_buffer, buffer_size, "[]");
    return TDX_SUCCESS;
}

TDX_BRIDGE_API int TDXBridge_RefreshCache(const char* market) {
    ClearError();

    if (!g_initialized) {
        SetError("桥接器未初始化");
        return TDX_ERROR_NOT_READY;
    }

    LogMessage(2, "刷新缓存：市场=%s", market ? market : "默认");

    // TODO: 实现缓存刷新功能
    return TDX_SUCCESS;
}

TDX_BRIDGE_API int TDXBridge_GetCacheStats(
    char* stats_buffer,
    int buffer_size
) {
    ClearError();

    if (!g_initialized) {
        SetError("桥接器未初始化");
        return TDX_ERROR_NOT_READY;
    }

    if (!stats_buffer || buffer_size <= 0) {
        SetError("无效参数");
        return TDX_ERROR_PARAM;
    }

    // 返回缓存统计
    snprintf(stats_buffer, buffer_size,
        "{\"size\": 0, \"hit_rate\": 0.0, \"backend\": \"memory\"}");
    return TDX_SUCCESS;
}

TDX_BRIDGE_API int TDXBridge_GetHealthStatus(
    char* status_buffer,
    int buffer_size
) {
    if (!status_buffer || buffer_size <= 0) {
        return TDX_ERROR_PARAM;
    }

    snprintf(status_buffer, buffer_size,
        "{\"status\": \"%s\", \"version\": \"%s\", \"python\": \"%s\"}",
        g_initialized ? "healthy" : "not_ready",
        g_version,
        g_initialized ? "initialized" : "not_loaded");

    return TDX_SUCCESS;
}

TDX_BRIDGE_API void TDXBridge_SetLogCallback(
    void (*callback)(int level, const char* message)
) {
    g_logCallback = callback;
    LogMessage(2, "日志回调函数已设置");
}

TDX_BRIDGE_API void TDXBridge_SetAlertCallback(
    void (*callback)(LP_TDX_ALERT_INFO alert)
) {
    g_alertCallback = callback;
    LogMessage(2, "告警回调函数已设置");
}

TDX_BRIDGE_API int TDXBridge_ExecutePythonScript(
    const char* script_code,
    char* result_buffer,
    int buffer_size,
    char* error_msg
) {
    ClearError();

    if (!g_initialized) {
        SetError("桥接器未初始化");
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_NOT_READY;
    }

    if (!script_code || !result_buffer || buffer_size <= 0) {
        SetError("无效参数");
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_PARAM;
    }

    LogMessage(2, "执行 Python 脚本...");

    // 执行 Python 代码
    PyObject* pMainModule = PyImport_AddModule("__main__");
    if (!pMainModule) {
        const char* py_error = PythonExceptionToString();
        SetError(py_error);
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_PYTHON;
    }

    PyObject* pResult = PyRun_String(script_code, Py_file_input,
                                      PyModule_GetDict(pMainModule),
                                      PyModule_GetDict(pMainModule));

    if (!pResult) {
        const char* py_error = PythonExceptionToString();
        SetError(py_error);
        if (error_msg) strcpy(error_msg, g_errorBuffer);
        return TDX_ERROR_PYTHON;
    }

    Py_DECREF(pResult);

    // 返回成功消息
    snprintf(result_buffer, buffer_size, "{\"status\": \"success\"}");

    LogMessage(2, "Python 脚本执行完成");
    return TDX_SUCCESS;
}

// ==================== DLL 入口函数 ====================

BOOL APIENTRY DllMain(HMODULE hModule, DWORD ul_reason_for_call, LPVOID lpReserved) {
    switch (ul_reason_for_call) {
    case DLL_PROCESS_ATTACH:
        LogMessage(2, "TDX Bridge DLL 已加载");
        DisableThreadLibraryCalls(hModule);
        break;
    case DLL_PROCESS_DETACH:
        if (g_initialized) {
            TDXBridge_Shutdown();
        }
        LogMessage(2, "TDX Bridge DLL 已卸载");
        break;
    case DLL_THREAD_ATTACH:
    case DLL_THREAD_DETACH:
        break;
    }
    return TRUE;
}
