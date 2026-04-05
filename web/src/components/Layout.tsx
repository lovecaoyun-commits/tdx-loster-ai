import React, { useState } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { useAuthStore } from '../hooks/useAuth';

const Layout: React.FC = () => {
  const { user, logout } = useAuthStore();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const navItems = [
    { path: '/', label: '📊 数据看板' },
    { path: '/screener', label: '🔍 选股中心' },
    { path: '/marketplace', label: '🧩 插件市场' },
  ];

  return (
    <div className="flex h-screen bg-gray-100">
      {/* 侧边栏 */}
      <aside
        className={`${
          sidebarOpen ? 'w-64' : 'w-16'
        } bg-dark text-white transition-all duration-300 ease-in-out`}
      >
        <div className="p-4">
          <h1 className={`text-xl font-bold ${!sidebarOpen && 'hidden'}`}>
            🦞 LOSter AI
          </h1>
        </div>

        <nav className="mt-4">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`block px-4 py-3 hover:bg-gray-700 transition-colors ${
                location.pathname === item.path ? 'bg-primary' : ''
              } ${!sidebarOpen && 'text-center'}`}
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="absolute bottom-0 w-full p-4 border-t border-gray-700">
          <div className={sidebarOpen ? '' : 'text-center'}>
            <p className="text-sm text-gray-400">{user?.username}</p>
            <p className="text-xs text-gray-500 capitalize">{user?.role}</p>
            <button
              onClick={logout}
              className="mt-2 text-xs text-danger hover:underline"
            >
              退出登录
            </button>
          </div>
        </div>
      </aside>

      {/* 主内容区 */}
      <main className="flex-1 overflow-auto">
        <header className="bg-white shadow px-6 py-4 flex justify-between items-center">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="text-gray-600 hover:text-gray-900"
          >
            ☰
          </button>
          <div className="flex items-center space-x-4">
            <span className="text-sm text-gray-600">
              API: {user?.usage.used_calls_today}/{user?.quota.daily_calls}
            </span>
          </div>
        </header>

        <div className="p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
};

export default Layout;
