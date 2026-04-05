/**
 * 通达信 - LOSter AI 技能处理器
 * 处理股票相关的用户请求
 */

const http = require('http');

// 配置
const CONFIG = {
    apiHost: 'localhost',
    apiPort: 8000,
    timeout: 30000
};

/**
 * 发送 HTTP 请求到 Agent Server
 */
async function sendRequest(path, method = 'GET', body = null) {
    return new Promise((resolve, reject) => {
        const options = {
            hostname: CONFIG.apiHost,
            port: CONFIG.apiPort,
            path: path,
            method: method,
            headers: {
                'Content-Type': 'application/json'
            }
        };

        const req = http.request(options, (res) => {
            let data = '';
            res.on('data', (chunk) => {
                data += chunk;
            });
            res.on('end', () => {
                try {
                    resolve(JSON.parse(data));
                } catch (e) {
                    reject(new Error('解析响应失败'));
                }
            });
        });

        req.on('error', (e) => {
            reject(new Error(`请求失败：${e.message}`));
        });

        if (body) {
            req.write(JSON.stringify(body));
        }

        req.setTimeout(CONFIG.timeout, () => {
            req.destroy();
            reject(new Error('请求超时'));
        });

        req.end();
    });
}

/**
 * 解析股票代码
 * 支持多种格式输入
 */
function parseStockCode(input) {
    // 已为标准格式
    if (/\d+\.\w+/.test(input)) {
        return input.toUpperCase();
    }

    // 6 位数字 + 市场
    const match6 = input.match(/^(\d{6})(?:\.(SH|SZ|HK|US))?$/i);
    if (match6) {
        const code = match6[1];
        const market = (match6[2] || 'SH').toUpperCase();
        return `${code}.${market}`;
    }

    // 美股代码
    if (/^[A-Z]{1,5}$/i.test(input)) {
        return `${input.toUpperCase()}.US`;
    }

    // 港股代码
    if (/^\d{5}$/i.test(input)) {
        return `${input}.HK`;
    }

    return null;
}

/**
 * 解析 K 线周期
 */
function parsePeriod(input) {
    const periodMap = {
        '1 分钟': '1m',
        '5 分钟': '5m',
        '15 分钟': '15m',
        '30 分钟': '30m',
        '1 小时': '1h',
        '日线': '1d',
        '周线': '1w',
        '月线': '1mon',
        '1m': '1m',
        '5m': '5m',
        '15m': '15m',
        '30m': '30m',
        '1h': '1h',
        '1d': '1d',
        '1w': '1w',
        '1mon': '1mon'
    };

    for (const [key, value] of Object.entries(periodMap)) {
        if (input.includes(key)) {
            return value;
        }
    }

    return '1d'; // 默认日线
}

/**
 * 处理用户请求
 */
async function handleRequest(input, context) {
    const userInput = input.toLowerCase();

    try {
        // 1. 实时行情查询
        if (userInput.includes('行情') || userInput.includes('股价') ||
            userInput.includes('股价') || userInput.includes('多少钱') ||
            userInput.includes('现价')) {

            const codeMatch = userInput.match(/(\d{6}|\d{5}|[A-Z]{1,5})/i);
            if (codeMatch) {
                const stockCode = parseStockCode(codeMatch[1]);
                if (stockCode) {
                    const result = await sendRequest('/api/quote', 'POST', {
                        stock_code: stockCode
                    });

                    if (result.success && result.data) {
                        const data = result.data;
                        return formatQuoteResponse(stockCode, data);
                    }
                }
            }
        }

        // 2. K 线数据查询
        if (userInput.includes('k 线') || userInput.includes('日线') ||
            userInput.includes('周线') || userInput.includes('分钟')) {

            const codeMatch = userInput.match(/(\d{6}|\d{5}|[A-Z]{1,5})/i);
            if (codeMatch) {
                const stockCode = parseStockCode(codeMatch[1]);
                const period = parsePeriod(userInput);

                const result = await sendRequest('/api/kline', 'POST', {
                    stock_list: [stockCode],
                    period: period,
                    count: 30
                });

                if (result.success && result.data) {
                    return formatKlineResponse(stockCode, period, result.data);
                }
            }
        }

        // 3. 股票信息查询
        if (userInput.includes('信息') || userInput.includes('市值') ||
            userInput.includes('市盈率') || userInput.includes('基本')) {

            const codeMatch = userInput.match(/(\d{6}|\d{5}|[A-Z]{1,5})/i);
            if (codeMatch) {
                const stockCode = parseStockCode(codeMatch[1]);

                const result = await sendRequest('/api/stock-info', 'POST', {
                    stock_code: stockCode
                });

                if (result.success && result.data) {
                    return formatStockInfoResponse(stockCode, result.data);
                }
            }
        }

        // 4. 健康检查
        if (userInput.includes('健康') || userInput.includes('状态')) {
            const result = await sendRequest('/api/health');
            return `服务状态：${result.status}\n通达信连接：${result.tdx_connected ? '已连接' : '未连接'}`;
        }

        // 默认响应
        return "我可以帮助您查询股票行情、K 线数据、股票信息等。请告诉我您想查询的股票代码或名称。";

    } catch (error) {
        console.error('处理请求失败:', error);
        return `处理请求时出错：${error.message}`;
    }
}

/**
 * 格式化行情响应
 */
function formatQuoteResponse(stockCode, data) {
    const fields = {
        'CurPrice': '当前价',
        'Open': '开盘价',
        'High': '最高价',
        'Low': '最低价',
        'LastClose': '昨收价',
        'Volume': '成交量',
        'Amount': '成交额',
        'CurTotVolume': '总股本',
        'LtlToShr': '流通股本'
    };

    let response = `📈 ${stockCode} 实时行情\n`;
    response += `━━━━━━━━━━━━━━\n`;

    for (const [key, label] of Object.entries(fields)) {
        if (data[key] !== undefined) {
            const value = parseFloat(data[key]).toLocaleString('zh-CN', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
            response += `${label}: ${value}\n`;
        }
    }

    response += `━━━━━━━━━━━━━━\n`;
    response += `更新时间：${new Date().toLocaleString('zh-CN')}`;

    return response;
}

/**
 * 格式化 K 线响应
 */
function formatKlineResponse(stockCode, period, data) {
    let response = `📊 ${stockCode} K 线数据 (${period})\n`;
    response += `━━━━━━━━━━━━━━\n`;

    // 统计涨跌
    let upCount = 0;
    let downCount = 0;

    if (data.Close && Object.keys(data.Close).length > 0) {
        const stockData = data.Close[stockCode];
        if (stockData && stockData.columns) {
            const closePrices = stockData.columns[0]?.data || [];
            const dates = stockData.index?.data || [];

            for (let i = 1; i < closePrices.length; i++) {
                if (closePrices[i] > closePrices[i - 1]) {
                    upCount++;
                } else if (closePrices[i] < closePrices[i - 1]) {
                    downCount++;
                }
            }

            response += `数据条数：${closePrices.length}\n`;
            response += `上涨天数：${upCount}\n`;
            response += `下跌天数：${downCount}\n`;

            if (closePrices.length > 0) {
                response += `最新收盘价：${closePrices[closePrices.length - 1].toFixed(2)}\n`;
            }

            if (dates.length > 0) {
                response += `数据范围：${dates[0]} 至 ${dates[dates.length - 1]}\n`;
            }
        }
    }

    response += `━━━━━━━━━━━━━━\n`;
    response += `提示：完整数据请查看图表或导出文件`;

    return response;
}

/**
 * 格式化股票信息响应
 */
function formatStockInfoResponse(stockCode, data) {
    let response = `📋 ${stockCode} 基本信息\n`;
    response += `━━━━━━━━━━━━━━\n`;

    const fields = {
        'Name': '股票名称',
        'Market': '市场',
        'Industry': '行业',
        'TotalShare': '总股本',
        'FloatShare': '流通股本',
        'PERatio': '市盈率',
        'PBRatio': '市净率'
    };

    for (const [key, label] of Object.entries(fields)) {
        if (data[key] !== undefined) {
            let value = data[key];
            if (!isNaN(parseFloat(value))) {
                value = parseFloat(value).toLocaleString('zh-CN', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                });
            }
            response += `${label}: ${value}\n`;
        }
    }

    response += `━━━━━━━━━━━━━━\n`;
    response += `更新时间：${new Date().toLocaleString('zh-CN')}`;

    return response;
}

// 导出函数
module.exports = {
    handleRequest,
    parseStockCode,
    parsePeriod,
    sendRequest
};
