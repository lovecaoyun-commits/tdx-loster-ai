import React, { useState, useEffect } from 'react';

interface Plugin {
  id: number;
  name: string;
  slug: string;
  description: string;
  category: string;
  tags: string[];
  author_name: string;
  downloads: number;
  avg_rating: number;
  total_ratings: number;
  latest_version: string;
  hot_score?: number;
  views?: number;
}

interface PluginDetail extends Plugin {
  long_description: string;
  status: string;
  total_comments: number;
  created_at: string;
  updated_at: string;
  versions: PluginVersion[];
  recent_ratings: PluginRating[];
}

interface PluginVersion {
  id: number;
  version: string;
  file_size: number;
  changelog: string;
  created_at: string;
}

interface PluginRating {
  id: number;
  user_id: number;
  rating: number;
  title: string;
  content: string;
  helpful_count: number;
  created_at: string;
}

const Marketplace: React.FC = () => {
  const [plugins, setPlugins] = useState<Plugin[]>([]);
  const [selectedPlugin, setSelectedPlugin] = useState<PluginDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'hot' | 'new' | 'top' | 'all'>('hot');
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [showUploadModal, setShowUploadModal] = useState(false);

  // API 基础 URL
  const API_BASE = '/api';

  // 分类列表
  const categories = [
    { id: 'all', name: '全部分类' },
    { id: 'screen', name: '🎯 选股' },
    { id: 'backtest', name: '📈 回测' },
    { id: 'data', name: '📊 数据' },
    { id: 'tool', name: '🔧 工具' },
  ];

  // 加载插件列表
  useEffect(() => {
    loadPlugins();
  }, [activeTab, selectedCategory]);

  const loadPlugins = async () => {
    setLoading(true);
    try {
      let endpoint = '/plugins/stats/hot';

      if (activeTab === 'new') {
        endpoint = '/plugins/stats/new';
      } else if (activeTab === 'top') {
        endpoint = '/plugins/stats/top-rated';
      } else if (activeTab === 'all') {
        endpoint = '/plugins';
        if (selectedCategory !== 'all') {
          endpoint += `?category=${selectedCategory}`;
        }
      }

      const res = await fetch(`${API_BASE}${endpoint}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (res.ok) {
        const data = await res.json();
        setPlugins(data);
      }
    } catch (error) {
      console.error('加载插件列表失败:', error);
    } finally {
      setLoading(false);
    }
  };

  // 搜索插件
  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;

    setLoading(true);
    try {
      const res = await fetch(
        `${API_BASE}/plugins/search?q=${encodeURIComponent(searchQuery)}`,
        {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        }
      );

      if (res.ok) {
        const data = await res.json();
        setPlugins(data);
        setActiveTab('all');
      }
    } catch (error) {
      console.error('搜索失败:', error);
    } finally {
      setLoading(false);
    }
  };

  // 查看插件详情
  const viewPluginDetail = async (pluginId: number) => {
    try {
      const res = await fetch(`${API_BASE}/plugins/${pluginId}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (res.ok) {
        const data = await res.json();
        setSelectedPlugin(data);
      }
    } catch (error) {
      console.error('加载插件详情失败:', error);
    }
  };

  // 下载插件
  const downloadPlugin = async (pluginId: number, versionId: number) => {
    try {
      const res = await fetch(`${API_BASE}/plugins/${pluginId}/versions/${versionId}/download`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (res.ok) {
        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `plugin-${pluginId}.zip`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);

        alert('下载成功！');
        loadPlugins(); // 刷新列表更新下载数
      }
    } catch (error) {
      console.error('下载失败:', error);
      alert('下载失败，请重试');
    }
  };

  // 渲染星级
  const renderStars = (rating: number) => {
    return '★'.repeat(Math.floor(rating)) + '☆'.repeat(5 - Math.floor(rating));
  };

  // 关闭详情页
  const closeDetail = () => {
    setSelectedPlugin(null);
  };

  return (
    <div>
      <div className="mb-6 flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-800">🧩 插件市场</h1>
          <p className="text-gray-600 mt-1">发现和分享强大的选股、回测和数据分析插件</p>
        </div>
        <button
          onClick={() => setShowUploadModal(true)}
          className="px-4 py-2 bg-primary text-white rounded-lg hover:bg-blue-600 transition-colors"
        >
          ➕ 上传插件
        </button>
      </div>

      {/* 搜索和筛选 */}
      <div className="mb-6 flex gap-4 flex-wrap">
        {/* 搜索框 */}
        <form onSubmit={handleSearch} className="flex-1 min-w-[200px]">
          <div className="flex">
            <input
              type="text"
              placeholder="搜索插件..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="flex-1 px-4 py-2 border border-gray-300 rounded-l-lg focus:outline-none focus:ring-2 focus:ring-primary"
            />
            <button
              type="submit"
              className="px-4 py-2 bg-primary text-white rounded-r-lg hover:bg-blue-600"
            >
              🔍
            </button>
          </div>
        </form>

        {/* 分类筛选 */}
        <div className="flex gap-2">
          {categories.map((cat) => (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.id)}
              className={`px-3 py-2 rounded-lg transition-colors ${
                selectedCategory === cat.id
                  ? 'bg-primary text-white'
                  : 'bg-white text-gray-700 hover:bg-gray-100'
              }`}
            >
              {cat.name}
            </button>
          ))}
        </div>

        {/* 排序标签 */}
        <div className="flex gap-2">
          <button
            onClick={() => setActiveTab('hot')}
            className={`px-4 py-2 rounded-lg transition-colors ${
              activeTab === 'hot' ? 'bg-primary text-white' : 'bg-white hover:bg-gray-100'
            }`}
          >
            🔥 热门
          </button>
          <button
            onClick={() => setActiveTab('new')}
            className={`px-4 py-2 rounded-lg transition-colors ${
              activeTab === 'new' ? 'bg-primary text-white' : 'bg-white hover:bg-gray-100'
            }`}
          >
            ✨ 最新
          </button>
          <button
            onClick={() => setActiveTab('top')}
            className={`px-4 py-2 rounded-lg transition-colors ${
              activeTab === 'top' ? 'bg-primary text-white' : 'bg-white hover:bg-gray-100'
            }`}
          >
            ⭐ 高分
          </button>
        </div>
      </div>

      {/* 插件列表 */}
      {loading ? (
        <div className="text-center py-12">
          <div className="inline-block animate-spin text-4xl">⏳</div>
          <p className="mt-4 text-gray-600">加载中...</p>
        </div>
      ) : plugins.length === 0 ? (
        <div className="text-center py-12 bg-white rounded-lg shadow">
          <p className="text-gray-500">暂无插件</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {plugins.map((plugin) => (
            <div
              key={plugin.id}
              onClick={() => viewPluginDetail(plugin.id)}
              className="bg-white rounded-lg shadow-md hover:shadow-xl transition-shadow cursor-pointer overflow-hidden"
            >
              {/* 卡片头部 - 渐变色 */}
              <div className="h-2 bg-gradient-to-r from-blue-500 via-purple-500 to-pink-500"></div>

              <div className="p-4">
                <div className="flex justify-between items-start mb-2">
                  <h3 className="text-lg font-bold text-gray-800 truncate flex-1">
                    {plugin.name}
                  </h3>
                  <span className="ml-2 px-2 py-1 text-xs bg-blue-100 text-blue-700 rounded">
                    v{plugin.latest_version}
                  </span>
                </div>

                <p className="text-sm text-gray-600 mb-3 line-clamp-2">
                  {plugin.description}
                </p>

                {/* 标签 */}
                <div className="flex flex-wrap gap-1 mb-3">
                  {plugin.tags.slice(0, 3).map((tag, idx) => (
                    <span
                      key={idx}
                      className="px-2 py-0.5 text-xs bg-gray-100 text-gray-600 rounded"
                    >
                      #{tag}
                    </span>
                  ))}
                </div>

                {/* 作者和统计 */}
                <div className="flex items-center justify-between text-xs text-gray-500 mb-3">
                  <span>👤 {plugin.author_name}</span>
                  <span>⬇️ {plugin.downloads}</span>
                </div>

                {/* 评分 */}
                <div className="flex items-center justify-between">
                  <div className="flex items-center">
                    <span className="text-yellow-500 mr-1">
                      {renderStars(plugin.avg_rating)}
                    </span>
                    <span className="text-sm font-medium">
                      {plugin.avg_rating.toFixed(1)}
                    </span>
                    <span className="text-xs text-gray-400 ml-1">
                      ({plugin.total_ratings})
                    </span>
                  </div>
                  <span className="text-xs text-gray-400">
                    {plugin.category}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 插件详情页模态框 */}
      {selectedPlugin && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg max-w-4xl w-full max-h-[90vh] overflow-auto">
            {/* 头部 */}
            <div className="sticky top-0 bg-white border-b px-6 py-4 flex justify-between items-center">
              <div>
                <h2 className="text-2xl font-bold">{selectedPlugin.name}</h2>
                <p className="text-sm text-gray-500">by {selectedPlugin.author_name}</p>
              </div>
              <button
                onClick={closeDetail}
                className="text-gray-400 hover:text-gray-600 text-2xl"
              >
                ✕
              </button>
            </div>

            {/* 内容 */}
            <div className="p-6">
              {/* 统计信息 */}
              <div className="grid grid-cols-4 gap-4 mb-6">
                <div className="text-center p-4 bg-gray-50 rounded-lg">
                  <div className="text-2xl font-bold text-blue-600">
                    {selectedPlugin.downloads}
                  </div>
                  <div className="text-sm text-gray-500">下载量</div>
                </div>
                <div className="text-center p-4 bg-gray-50 rounded-lg">
                  <div className="text-2xl font-bold text-yellow-600">
                    {selectedPlugin.avg_rating.toFixed(1)}
                  </div>
                  <div className="text-sm text-gray-500">评分</div>
                </div>
                <div className="text-center p-4 bg-gray-50 rounded-lg">
                  <div className="text-2xl font-bold text-green-600">
                    {selectedPlugin.views || 0}
                  </div>
                  <div className="text-sm text-gray-500">浏览</div>
                </div>
                <div className="text-center p-4 bg-gray-50 rounded-lg">
                  <div className="text-2xl font-bold text-purple-600">
                    {selectedPlugin.total_comments}
                  </div>
                  <div className="text-sm text-gray-500">评论</div>
                </div>
              </div>

              {/* 详细描述 */}
              <div className="mb-6">
                <h3 className="text-lg font-bold mb-2">📖 插件介绍</h3>
                <div className="prose max-w-none bg-gray-50 p-4 rounded-lg">
                  {selectedPlugin.long_description || selectedPlugin.description}
                </div>
              </div>

              {/* 版本历史 */}
              <div className="mb-6">
                <h3 className="text-lg font-bold mb-2">📦 版本历史</h3>
                <div className="space-y-2">
                  {selectedPlugin.versions.map((version) => (
                    <div
                      key={version.id}
                      className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                    >
                      <div>
                        <div className="font-medium">v{version.version}</div>
                        {version.changelog && (
                          <div className="text-sm text-gray-500">{version.changelog}</div>
                        )}
                        <div className="text-xs text-gray-400">
                          {(version.file_size / 1024).toFixed(2)} KB · {new Date(version.created_at).toLocaleDateString()}
                        </div>
                      </div>
                      <button
                        onClick={() => downloadPlugin(selectedPlugin.id, version.id)}
                        className="px-4 py-2 bg-primary text-white rounded hover:bg-blue-600 transition-colors"
                      >
                        ⬇️ 下载
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              {/* 最新评论 */}
              {selectedPlugin.recent_ratings && selectedPlugin.recent_ratings.length > 0 && (
                <div>
                  <h3 className="text-lg font-bold mb-2">💬 最新评论</h3>
                  <div className="space-y-3">
                    {selectedPlugin.recent_ratings.map((rating) => (
                      <div key={rating.id} className="p-3 bg-gray-50 rounded-lg">
                        <div className="flex items-center justify-between mb-2">
                          <div className="flex items-center">
                            <span className="text-yellow-500 mr-2">
                              {renderStars(rating.rating)}
                            </span>
                            <span className="font-medium">{rating.title}</span>
                          </div>
                          <span className="text-xs text-gray-400">
                            {new Date(rating.created_at).toLocaleDateString()}
                          </span>
                        </div>
                        {rating.content && (
                          <p className="text-gray-600 text-sm">{rating.content}</p>
                        )}
                        {rating.helpful_count > 0 && (
                          <div className="text-xs text-gray-400 mt-2">
                            👍 {rating.helpful_count} 人觉得有帮助
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* 上传插件模态框 */}
      {showUploadModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg max-w-2xl w-full p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-bold">上传插件</h2>
              <button
                onClick={() => setShowUploadModal(false)}
                className="text-gray-400 hover:text-gray-600 text-2xl"
              >
                ✕
              </button>
            </div>

            <div className="text-center py-8 text-gray-500">
              <p className="mb-4">🚧 功能开发中...</p>
              <p className="text-sm">请联系管理员或使用 API 上传插件</p>
            </div>

            <div className="mt-4 text-center">
              <button
                onClick={() => setShowUploadModal(false)}
                className="px-4 py-2 bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
              >
                关闭
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Marketplace;
