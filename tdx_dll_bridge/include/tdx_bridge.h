/**
 * 通达信 DLL 桥接头文件
 * TDX LOSter AI Bridge - 通达信与 AI 智能选股系统桥接器
 *
 * 功能：
 * 1. 提供通达信可调用的标准 DLL 接口
 * 2. 集成 ML 智能选股、分布式缓存、实盘监控
 * 3. 支持选股结果返回和预警推送
 */

#ifndef _TDX_BRIDGE_H_
#define _TDX_BRIDGE_H_

#ifdef _MSC_VER
    #ifdef TDX_BRIDGE_EXPORTS
        #define TDX_BRIDGE_API __declspec(dllexport)
    #else
        #define TDX_BRIDGE_API __declspec(dllimport)
    #endif
#else
    #define TDX_BRIDGE_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

#include <windows.h>
#include <stdio.h>

// ==================== 常量定义 ====================

// 数据最大长度
#define MAX_STOCK_CODE_LEN      16      // 股票代码最大长度
#define MAX_STOCK_NAME_LEN      32      // 股票名称最大长度
#define MAX_STOCK_LIST_SIZE     5000    // 最大股票数量
#define MAX_DATA_BUFFER_SIZE    65536   // 数据缓冲区大小
#define MAX_MESSAGE_LEN         1024    // 消息最大长度
#define MAX_ERROR_LEN           512     // 错误信息最大长度

// 返回值代码
#define TDX_SUCCESS             0       // 成功
#define TDX_ERROR_INIT          -1      // 初始化失败
#define TDX_ERROR_PARAM         -2      // 参数错误
#define TDX_ERROR_MEMORY        -3      // 内存不足
#define TDX_ERROR_TIMEOUT       -4      // 超时
#define TDX_ERROR_NOT_READY     -5      // 未准备好
#define TDX_ERROR_PYTHON        -6      // Python 调用失败

// 选股策略类型
#define STRATEGY_MOMENTUM       0       // 动量策略
#define STRATEGY_VALUE          1       // 价值策略
#define STRATEGY_GROWTH         2       // 成长策略
#define STRATEGY_BALANCED       3       // 平衡策略
#define STRATEGY_CUSTOM         4       // 自定义策略

// 告警级别
#define ALERT_INFO              0       // 信息
#define ALERT_WARNING           1       // 警告
#define ALERT_CRITICAL          2       // 严重
#define ALERT_EMERGENCY         3       // 紧急

// ==================== 数据结构定义 ====================

// 股票基本信息
typedef struct {
    char code[MAX_STOCK_CODE_LEN];      // 股票代码
    char name[MAX_STOCK_NAME_LEN];      // 股票名称
    double price;                        // 当前价格
    double change_percent;              // 涨跌幅 (%)
    double volume;                       // 成交量
    double amount;                       // 成交额
    double high;                         // 最高价
    double low;                          // 最低价
    double open;                         // 开盘价
    double pre_close;                    // 昨收
} TDX_STOCK_INFO, *LP_TDX_STOCK_INFO;

// 选股结果
typedef struct {
    char code[MAX_STOCK_CODE_LEN];      // 股票代码
    double score;                        // 综合评分
    double tech_score;                  // 技术面得分
    double fund_score;                  // 基本面得分
    double flow_score;                  // 资金流得分
    double sentiment_score;             // 情绪面得分
    int rank;                           // 排名
} TDX_STOCK_RESULT, *LP_TDX_STOCK_RESULT;

// 告警信息
typedef struct {
    char code[MAX_STOCK_CODE_LEN];      // 股票代码
    char message[MAX_MESSAGE_LEN];      // 告警消息
    int level;                          // 告警级别
    double price;                        // 触发价格
    __int64 timestamp;                  // 时间戳 (毫秒)
} TDX_ALERT_INFO, *LP_TDX_ALERT_INFO;

// 初始化配置
typedef struct {
    char python_path[512];              // Python 解释器路径
    char script_path[512];              // Python 脚本路径
    char config_path[512];              // 配置文件路径
    int log_level;                      // 日志级别 (0-4)
    int enable_cache;                   // 启用缓存 (0/1)
    int enable_monitor;                 // 启用监控 (0/1)
} TDX_INIT_CONFIG, *LP_TDX_INIT_CONFIG;

// ==================== DLL 导出函数声明 ====================

/**
 * 获取 DLL 版本信息
 * @return 版本号字符串 (格式：major.minor.patch)
 */
TDX_BRIDGE_API const char* TDXBridge_GetVersion();

/**
 * 获取 DLL 版权信息
 * @return 版权信息字符串
 */
TDX_BRIDGE_API const char* TDXBridge_GetCopyright();

/**
 * 初始化桥接器
 * 加载 Python 环境，初始化 AI 选股模块
 * @param config 初始化配置
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_Initialize(LP_TDX_INIT_CONFIG config);

/**
 * 关闭桥接器
 * 释放资源，卸载 Python 环境
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_Shutdown();

/**
 * 检查桥接器是否已初始化
 * @return 1 已初始化，0 未初始化
 */
TDX_BRIDGE_API int TDXBridge_IsReady();

/**
 * 执行智能选股
 * @param strategy 选股策略 (STRATEGY_*)
 * @param stock_pool 股票池代码 (如"沪深 A 股")
 * @param max_results 最大返回数量 (-1 表示全部)
 * @param results 输出结果数组
 * @param max_size 结果数组最大容量
 * @param error_msg 错误信息缓冲区
 * @return 实际选出的股票数量，负数表示失败
 */
TDX_BRIDGE_API int TDXBridge_RunStockScreener(
    int strategy,
    const char* stock_pool,
    int max_results,
    LP_TDX_STOCK_RESULT results,
    int max_size,
    char* error_msg
);

/**
 * 获取单只股票的分析报告
 * @param stock_code 股票代码 (如"600519.SH")
 * @param report_buffer 报告内容缓冲区
 * @param buffer_size 缓冲区大小
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_GetStockAnalysis(
    const char* stock_code,
    char* report_buffer,
    int buffer_size
);

/**
 * 设置监控告警条件
 * @param stock_code 股票代码
 * @param alert_type 告警类型 (1=价格，2=涨跌幅，3=成交量，4=均线突破)
 * @param condition 条件表达式 (如">=1800",">5%")
 * @param alert_level 告警级别
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_SetAlertCondition(
    const char* stock_code,
    int alert_type,
    const char* condition,
    int alert_level
);

/**
 * 删除监控告警条件
 * @param stock_code 股票代码
 * @param alert_id 告警 ID(0 表示删除该股票所有告警)
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_RemoveAlertCondition(
    const char* stock_code,
    int alert_id
);

/**
 * 获取告警信息
 * @param alert_buffer 告警信息缓冲区 (JSON 格式)
 * @param buffer_size 缓冲区大小
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_GetAlerts(
    char* alert_buffer,
    int buffer_size
);

/**
 * 刷新股票数据缓存
 * @param market 市场代码 (AG=A 股，HK=港股，US=美股)
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_RefreshCache(const char* market);

/**
 * 获取缓存统计信息
 * @param stats_buffer 统计信息缓冲区 (JSON 格式)
 * @param buffer_size 缓冲区大小
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_GetCacheStats(
    char* stats_buffer,
    int buffer_size
);

/**
 * 获取系统健康状态
 * @param status_buffer 状态信息缓冲区 (JSON 格式)
 * @param buffer_size 缓冲区大小
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_GetHealthStatus(
    char* status_buffer,
    int buffer_size
);

/**
 * 设置日志回调函数
 * @param callback 回调函数指针
 */
TDX_BRIDGE_API void TDXBridge_SetLogCallback(
    void (*callback)(int level, const char* message)
);

/**
 * 设置告警回调函数
 * @param callback 回调函数指针
 */
TDX_BRIDGE_API void TDXBridge_SetAlertCallback(
    void (*callback)(LP_TDX_ALERT_INFO alert)
);

/**
 * 执行自定义 Python 脚本
 * @param script_code Python 脚本代码
 * @param result_buffer 结果缓冲区
 * @param buffer_size 缓冲区大小
 * @param error_msg 错误信息缓冲区
 * @return TDX_SUCCESS 成功，其他失败
 */
TDX_BRIDGE_API int TDXBridge_ExecutePythonScript(
    const char* script_code,
    char* result_buffer,
    int buffer_size,
    char* error_msg
);

#ifdef __cplusplus
}
#endif

#endif // _TDX_BRIDGE_H_
