import React, { useState, useEffect } from 'react';
import { useAuthStore } from '../hooks/useAuth';
import { userApi, blockApi, stockApi, healthApi } from '../utils/api';

interface HotBlock {
  code: string;
  name: string;
  change_rate: number;
  main_flow_in: number;
  rank: number;
}

interface MarketData {
  code: string;
  name: string;
  price: number;
  change_rate: number;
  volume: number;
}

const Dashboard: React.FC = () => {
  const { user, updateUser } = useAuthStore();
  const [hotBlocks, setHotBlocks] = useState<HotBlock[]>([]);
  const [loading, setLoading] = useState(true);
  const [quote, setQuote] = useState<any>(null);
  const [marketData, setMarketData] = useState<MarketData[]>([]);
  const [serviceStatus, setServiceStatus] = useState<any>(null);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  useEffect(() => {
    loadData();
    loadUserInfo();
    // 每 30 秒自动刷新一次数据
    const interval = setInterval(() => {
      loadData();
      setLastUpdate(new Date());
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  const loadUserInfo = async () => {
    try {
      const data: any = await userApi.getCurrentUser();
      updateUser(data);
    } catch (err) {
      console.error('加载用户信息失败:', err);
    }
  };

  const loadData = async () => {
    setLoading(true);
    try {
      // 加载服务状态
      try {
        const statusData = await healthApi.getHealth();
        setServiceStatus(statusData);
      } catch (e) {
        console.log('服务状态加载失败');
      }

      // 加载热门板块
      const blockData: any = await blockApi.getHotBlocks();
      if (blockData.success && blockData.data.blocks) {
        setHotBlocks(blockData.data.blocks.slice(0, 10));
      }

      // 加载贵州茅台行情作为示例
      try {
        const quoteData: any = await stockApi.getQuote({ stock_code: '600519.SH' });
        if (quoteData.success) {
          setQuote(quoteData.data);
        }
      } catch (e) {
        console.log('行情数据加载失败 (可能需要通达信连接)');
      }

      // 加载多个热门股票行情
      const popularStocks = [
        { code: '000001.SZ', name: '平安银行' },
        { code: '000002.SZ', name: '万科 A' },
        { code: '600036.SH', name: '招商银行' },
        { code: '601318.SH', name: '中国平安' },
        { code: '300750.SZ', name: '宁德时代' },
      ];

      const marketPromises = popularStocks.map(async (stock) => {
        try {
          const res: any = await stockApi.getQuote({ stock_code: stock.code });
          if (res.success && res.data) {
            return {
              code: stock.code,
              name: stock.name,
              price: res.data.price || 0,
              change_rate: res.data.change_percent || 0,
              volume: res.data.volume || 0,
            };
          }
        } catch (e) {
          // 忽略单个股票加载失败
        }
        return null;
      });

      const results = await Promise.all(marketPromises);
      setMarketData(results.filter((item): item is MarketData => item !== null));
    } catch (err) {
      console.error('加载数据失败:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">📊 数据看板</h1>
          <p className="text-sm text-gray-500 mt-1">
            最后更新：{lastUpdate.toLocaleTimeString('zh-CN')}
          </p>
        </div>
        <div className="flex items-center gap-4">
          {/* 服务状态指示器 */}
          <div className="flex items-center gap-2">
            <div className={`w-3 h-3 rounded-full ${
              serviceStatus?.status === 'healthy' ? 'bg-green-500' : 'bg-yellow-500'
            } animate-pulse`}></div>
            <span className="text-sm text-gray-600">
              {serviceStatus?.tdx_connected ? '🟢 通达信已连接' : '🟡 通达信未连接'}
            </span>
          </div>
          <button
            onClick={loadData}
            className="bg-primary text-white px-4 py-2 rounded hover:bg-green-700 transition-colors"
          >
            🔄 刷新
          </button>
        </div>
      </div>

      {/* 用户概览 */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-gradient-to-br from-blue-50 to-blue-100 p-6 rounded-lg shadow hover:shadow-lg transition-shadow">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-gray-600 text-sm font-medium">今日 API 调用</h3>
              <p className="text-3xl font-bold text-blue-600 mt-2">
                {user?.usage?.used_calls_today || 0}
              </p>
              <p className="text-xs text-gray-500 mt-1">
                限额：{user?.quota?.daily_calls || 1000}
              </p>
            </div>
            <div className="text-4xl opacity-30">📡</div>
          </div>
          <div className="mt-3">
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className="bg-blue-500 h-2 rounded-full transition-all duration-500"
                style={{
                  width: `${Math.min(100, ((user?.usage?.used_calls_today || 0) / (user?.quota?.daily_calls || 1000)) * 100)}%`
                }}
              ></div>
            </div>
          </div>
        </div>

        <div className="bg-gradient-to-br from-purple-50 to-purple-100 p-6 rounded-lg shadow hover:shadow-lg transition-shadow">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-gray-600 text-sm font-medium">今日回测次数</h3>
              <p className="text-3xl font-bold text-purple-600 mt-2">
                {user?.usage?.used_backtests_today || 0}
              </p>
              <p className="text-xs text-gray-500 mt-1">
                限额：{user?.quota?.daily_backtests || 10}
              </p>
            </div>
            <div className="text-4xl opacity-30">📈</div>
          </div>
          <div className="mt-3">
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className="bg-purple-500 h-2 rounded-full transition-all duration-500"
                style={{
                  width: `${Math.min(100, ((user?.usage?.used_backtests_today || 0) / (user?.quota?.daily_backtests || 10)) * 100)}%`
                }}
              ></div>
            </div>
          </div>
        </div>

        <div className="bg-gradient-to-br from-green-50 to-green-100 p-6 rounded-lg shadow hover:shadow-lg transition-shadow">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-gray-600 text-sm font-medium">账户角色</h3>
              <p className="text-2xl font-bold text-green-600 mt-2">
                {user?.role === 'admin' ? '👑 管理员' :
                 user?.role === 'vip' ? '⭐ VIP' : '👤 普通用户'}
              </p>
              <p className="text-xs text-gray-500 mt-1">
                {user?.username}
              </p>
            </div>
            <div className="text-4xl opacity-30">
              {user?.role === 'admin' ? '👑' : user?.role === 'vip' ? '⭐' : '👤'}
            </div>
          </div>
        </div>

        <div className="bg-gradient-to-br from-orange-50 to-orange-100 p-6 rounded-lg shadow hover:shadow-lg transition-shadow">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-gray-600 text-sm font-medium">API Key</h3>
              <p className="text-xs font-mono text-gray-700 mt-2 bg-white px-2 py-1 rounded border">
                {user?.api_key?.substring(0, 16)}...
              </p>
              <p className="text-xs text-gray-500 mt-1">
                用于程序化访问
              </p>
            </div>
            <div className="text-4xl opacity-30">🔑</div>
          </div>
        </div>
      </div>

      {/* 热门板块 */}
      <div className="bg-white rounded-lg shadow">
        <div className="p-4 border-b">
          <h2 className="text-lg font-bold">🔥 热门板块</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">排名</th>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">板块名称</th>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">涨跌幅</th>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">主力净流入 (万)</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-gray-500">
                    加载中...
                  </td>
                </tr>
              ) : hotBlocks.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-gray-500">
                    暂无数据 (请确保服务已启动)
                  </td>
                </tr>
              ) : (
                hotBlocks.map((block) => (
                  <tr key={block.code} className="border-t hover:bg-gray-50">
                    <td className="px-4 py-3 text-sm">
                      <span className={`inline-block w-6 h-6 text-center leading-6 rounded-full ${
                        block.rank <= 3 ? 'bg-red-100 text-danger' : 'bg-gray-100'
                      }`}>
                        {block.rank}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm font-medium">{block.name}</td>
                    <td className={`px-4 py-3 text-sm font-bold ${
                      block.change_rate >= 0 ? 'up' : 'down'
                    }`}>
                      {block.change_rate >= 0 ? '+' : ''}{block.change_rate.toFixed(2)}%
                    </td>
                    <td className={`px-4 py-3 text-sm ${
                      block.main_flow_in >= 0 ? 'up' : 'down'
                    }`}>
                      {block.main_flow_in >= 0 ? '+' : ''}{(block.main_flow_in / 10000).toFixed(2)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* 热门股票行情 */}
      <div className="bg-white rounded-lg shadow">
        <div className="p-4 border-b flex justify-between items-center">
          <h2 className="text-lg font-bold">🔥 热门股票实时行情</h2>
          <span className="text-xs text-gray-500">自动刷新中</span>
        </div>
        <div className="p-4">
          {marketData.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4">
              {marketData.map((stock) => (
                <div
                  key={stock.code}
                  className={`p-4 rounded-lg border-2 transition-all duration-300 hover:shadow-lg ${
                    stock.change_rate >= 0
                      ? 'bg-red-50 border-red-200'
                      : 'bg-green-50 border-green-200'
                  }`}
                >
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <p className="text-xs text-gray-600">{stock.name}</p>
                      <p className="text-xs text-gray-400">{stock.code.split('.')[0]}</p>
                    </div>
                    <span className={`text-xs font-bold px-2 py-1 rounded ${
                      stock.change_rate >= 0
                        ? 'bg-red-500 text-white'
                        : 'bg-green-500 text-white'
                    }`}>
                      {stock.change_rate >= 0 ? '+' : ''}{stock.change_rate.toFixed(2)}%
                    </span>
                  </div>
                  <p className={`text-2xl font-bold ${
                    stock.change_rate >= 0 ? 'text-red-600' : 'text-green-600'
                  }`}>
                    ¥{stock.price.toFixed(2)}
                  </p>
                  <p className="text-xs text-gray-500 mt-2">
                    成交量：{(stock.volume / 10000).toFixed(2)}万手
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 text-center py-8">
              暂无行情数据 (通达信可能未连接)
            </p>
          )}
        </div>
      </div>

      {/* 示例行情 - 贵州茅台 */}
      <div className="bg-white rounded-lg shadow">
        <div className="p-4 border-b">
          <h2 className="text-lg font-bold">🍶 贵州茅台 (600519.SH) - 实时行情</h2>
        </div>
        <div className="p-4">
          {quote ? (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="text-center p-4 bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg">
                <p className="text-gray-500 text-xs mb-1">最新价</p>
                <p className={`text-3xl font-bold ${quote.change_percent >= 0 ? 'text-red-600' : 'text-green-600'}`}>
                  ¥{quote.price?.toFixed(2)}
                </p>
              </div>
              <div className="text-center p-4 bg-gradient-to-br from-red-50 to-red-100 rounded-lg">
                <p className="text-gray-500 text-xs mb-1">涨跌幅</p>
                <p className={`text-3xl font-bold ${quote.change_percent >= 0 ? 'text-red-600' : 'text-green-600'}`}>
                  {quote.change_percent >= 0 ? '+' : ''}{quote.change_percent.toFixed(2)}%
                </p>
              </div>
              <div className="text-center p-4 bg-gradient-to-br from-purple-50 to-purple-100 rounded-lg">
                <p className="text-gray-500 text-xs mb-1">成交量</p>
                <p className="text-2xl font-bold text-purple-600">
                  {(quote.volume || 0) / 10000}万手
                </p>
              </div>
              <div className="text-center p-4 bg-gradient-to-br from-green-50 to-green-100 rounded-lg">
                <p className="text-gray-500 text-xs mb-1">成交额</p>
                <p className="text-2xl font-bold text-green-600">
                  ¥{(quote.turnover / 100000000).toFixed(2)}亿
                </p>
              </div>
            </div>
          ) : (
            <div className="text-center py-12">
              <div className="text-6xl mb-4">📡</div>
              <p className="text-gray-500">正在连接通达信获取行情数据...</p>
              <p className="text-xs text-gray-400 mt-2">如长时间未响应，请检查通达信软件是否运行</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
