import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../hooks/useAuth';
import { userApi } from '../utils/api';

const Login: React.FC = () => {
  const navigate = useNavigate();
  const { login } = useAuthStore();
  const [isRegister, setIsRegister] = useState(false);
  const [formData, setFormData] = useState({
    username: '',
    password: '',
    qq_id: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const endpoint = isRegister ? 'register' : 'login';
      const { data }: any = await userApi[endpoint]({
        username: formData.username,
        password: formData.password,
        qq_id: formData.qq_id || undefined,
      });

      login(data.access_token, data.user_info as any);
      navigate('/');
    } catch (err: any) {
      setError(err.response?.data?.detail || '操作失败，请重试');
    } finally {
      setLoading(false);
    }
  };

  const handleQQLogin = async () => {
    if (!formData.qq_id) {
      setError('请输入 QQ 号');
      return;
    }

    setLoading(true);
    try {
      const { data }: any = await userApi.qqLogin({ qq_id: formData.qq_id });
      login(data.access_token, data.user_info as any);
      navigate('/');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'QQ 登录失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 to-gray-800">
      <div className="bg-white p-8 rounded-lg shadow-2xl w-full max-w-md">
        <h1 className="text-3xl font-bold text-center mb-2">🦞 LOSter AI</h1>
        <p className="text-center text-gray-600 mb-8">通达信智能选股平台</p>

        {error && (
          <div className="bg-red-50 text-danger p-3 rounded mb-4 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {isRegister ? '用户名' : '用户名/QQ 号'}
            </label>
            <input
              type="text"
              value={formData.username}
              onChange={(e) =>
                setFormData({ ...formData, username: e.target.value })
              }
              className="w-full px-4 py-2 border border-gray-300 rounded focus:ring-2 focus:ring-primary focus:border-transparent"
              placeholder="请输入用户名"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              密码
            </label>
            <input
              type="password"
              value={formData.password}
              onChange={(e) =>
                setFormData({ ...formData, password: e.target.value })
              }
              className="w-full px-4 py-2 border border-gray-300 rounded focus:ring-2 focus:ring-primary focus:border-transparent"
              placeholder="请输入密码"
              required
            />
          </div>

          {!isRegister && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                QQ 号 (快捷登录)
              </label>
              <input
                type="text"
                value={formData.qq_id}
                onChange={(e) =>
                  setFormData({ ...formData, qq_id: e.target.value })
                }
                className="w-full px-4 py-2 border border-gray-300 rounded focus:ring-2 focus:ring-primary focus:border-transparent"
                placeholder="输入 QQ 号快速登录"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-primary text-white py-2 px-4 rounded hover:bg-green-700 transition-colors disabled:opacity-50"
          >
            {loading ? '加载中...' : isRegister ? '注册' : '登录'}
          </button>
        </form>

        {!isRegister && (
          <div className="mt-4">
            <button
              onClick={handleQQLogin}
              disabled={loading || !formData.qq_id}
              className="w-full bg-blue-500 text-white py-2 px-4 rounded hover:bg-blue-600 transition-colors disabled:opacity-50"
            >
              QQ 快捷登录
            </button>
          </div>
        )}

        <div className="mt-6 text-center">
          <button
            onClick={() => {
              setIsRegister(!isRegister);
              setError('');
            }}
            className="text-sm text-primary hover:underline"
          >
            {isRegister ? '已有账户？去登录' : '没有账户？去注册'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default Login;
