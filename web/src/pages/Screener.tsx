import React, { useState } from 'react';
import { screenerApi, aiApi } from '../utils/api';

interface StockResult {
  code: string;
  name: string;
  score?: number;
  reason?: string;
}

const Screener: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'condition' | 'ai'>('condition');
  const [strategy, setStrategy] = useState('kdj_low');
  const [stockCode, setStockCode] = useState('');
  const [results, setResults] = useState<StockResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [aiResult, setAiResult] = useState<any>(null);

  const strategies = [
    { value: 'kdj_low', label: '📊 KDJ 低位选股' },
    { value: 'ma_cross', label: '📈 均线金叉选股' },
    { value: 'volume_break', label: '💥 放量突破选股' },
    { value: 'boll_break', label: '📉 布林带突破' },
    { value: 'rsi_oversold', label: '📊 RSI 超卖选股' },
    { value: 'macd_golden', label: '📈 MACD 金叉选股' },
  ];

  const handleConditionScreen = async () => {
    setLoading(true);
    try {
      const { data }: any = await screenerApi.screen({
        conditions: [{ type: 'strategy', value: strategy }],
      });
      if (data?.success) {
        setResults(
          data.data.results.map((stock: any) => ({
            code: stock.code,
            name: stock.name,
          }))
        );
      }
    } catch (err) {
      console.error('选股失败:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleBacktest = async () => {
    if (!stockCode) {
      alert('请输入股票代码');
      return;
    }

    setLoading(true);
    try {
      const { data }: any = await screenerApi.quickBacktest({
        strategy,
        stock_code: stockCode,
      });

      if (data?.success) {
        alert(
          `回测完成!\n总收益率：${data.result.total_return.toFixed(2)}%\n夏普比率：${data.result.sharpe_ratio.toFixed(2)}`
        );
      }
    } catch (err) {
      console.error('回测失败:', err);
      alert('回测失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  const handleAiSelect = async () => {
    setLoading(true);
    try {
      const { data }: any = await aiApi.select({
        model_type: 'multi_factor',
        top_n: 10,
      });

      if (data?.success) {
        setAiResult(data);
        setResults(
          data.data.selections.map((sel: any) => ({
            code: sel.code,
            name: sel.name,
            score: sel.score,
            reason: sel.reason,
          }))
        );
      }
    } catch (err) {
      console.error('AI 选股失败:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">🔍 选股中心</h1>

      {/* 选项卡 */}
      <div className="flex space-x-2 border-b">
        <button
          onClick={() => setActiveTab('condition')}
          className={`px-4 py-2 ${
            activeTab === 'condition'
              ? 'border-b-2 border-primary text-primary'
              : 'text-gray-600'
          }`}
        >
          条件选股
        </button>
        <button
          onClick={() => setActiveTab('ai')}
          className={`px-4 py-2 ${
            activeTab === 'ai'
              ? 'border-b-2 border-primary text-primary'
              : 'text-gray-600'
          }`}
        >
          AI 智能选股
        </button>
      </div>

      {/* 条件选股 */}
      {activeTab === 'condition' && (
        <div className="bg-white p-6 rounded-lg shadow">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                选择策略
              </label>
              <select
                value={strategy}
                onChange={(e) => setStrategy(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded focus:ring-2 focus:ring-primary"
              >
                {strategies.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                回测股票代码 (可选)
              </label>
              <input
                type="text"
                value={stockCode}
                onChange={(e) => setStockCode(e.target.value)}
                placeholder="如：600519.SH"
                className="w-full px-4 py-2 border border-gray-300 rounded focus:ring-2 focus:ring-primary"
              />
            </div>
          </div>

          <div className="flex space-x-2">
            <button
              onClick={handleConditionScreen}
              disabled={loading}
              className="bg-primary text-white px-6 py-2 rounded hover:bg-green-700 disabled:opacity-50"
            >
              {loading ? '执行中...' : '🚀 执行选股'}
            </button>
            {stockCode && (
              <button
                onClick={handleBacktest}
                disabled={loading}
                className="bg-blue-500 text-white px-6 py-2 rounded hover:bg-blue-600 disabled:opacity-50"
              >
                📊 回测策略
              </button>
            )}
          </div>
        </div>
      )}

      {/* AI 选股 */}
      {activeTab === 'ai' && (
        <div className="bg-white p-6 rounded-lg shadow">
          <p className="text-gray-600 mb-4">
            基于多因子 AI 模型的智能选股，综合技术面、基本面、资金流三维评分
          </p>

          <button
            onClick={handleAiSelect}
            disabled={loading}
            className="bg-primary text-white px-6 py-2 rounded hover:bg-green-700 disabled:opacity-50"
          >
            {loading ? '分析中...' : '🤖 AI 智能选股'}
          </button>

          {aiResult && (
            <div className="mt-4 p-4 bg-gray-50 rounded">
              <h3 className="font-bold mb-2">📊 分析结果</h3>
              <div className="grid grid-cols-3 gap-4 text-sm">
                <div>
                  <span className="text-gray-500">平均评分:</span>
                  <span className="ml-2 font-bold">
                    {(aiResult.data.average_score || 0).toFixed(2)}
                  </span>
                </div>
                <div>
                  <span className="text-gray-500">推荐数量:</span>
                  <span className="ml-2 font-bold">{aiResult.data.selections?.length || 0}</span>
                </div>
                <div>
                  <span className="text-gray-500">模型类型:</span>
                  <span className="ml-2 font-bold capitalize">{aiResult.data.model_type}</span>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 结果展示 */}
      {results.length > 0 && (
        <div className="bg-white rounded-lg shadow">
          <div className="p-4 border-b">
            <h2 className="text-lg font-bold">📋 选股结果 ({results.length}只)</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">股票代码</th>
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">股票名称</th>
                  {activeTab === 'ai' && (
                    <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">AI 评分</th>
                  )}
                  <th className="px-4 py-3 text-left text-sm font-medium text-gray-500">
                    {activeTab === 'ai' ? '推荐理由' : '入选原因'}
                  </th>
                </tr>
              </thead>
              <tbody>
                {results.map((stock, index) => (
                  <tr key={index} className="border-t hover:bg-gray-50">
                    <td className="px-4 py-3 text-sm font-mono">{stock.code}</td>
                    <td className="px-4 py-3 text-sm font-medium">{stock.name}</td>
                    {activeTab === 'ai' && (
                      <td className="px-4 py-3 text-sm">
                        <span className={`px-2 py-1 rounded text-xs font-bold ${
                          (stock.score || 0) >= 80 ? 'bg-red-100 text-danger' :
                          (stock.score || 0) >= 60 ? 'bg-yellow-100 text-yellow-800' :
                          'bg-gray-100 text-gray-600'
                        }`}>
                          {stock.score?.toFixed(1) || 'N/A'}
                        </span>
                      </td>
                    )}
                    <td className="px-4 py-3 text-sm text-gray-600">
                      {stock.reason || '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default Screener;
