import axios from 'axios';

const API_BASE = '/api';

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
});

// 请求拦截器 - 添加 Token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// 响应拦截器 - 处理错误
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// 用户相关 API
export const userApi = {
  login: (data: { username: string; password: string }) =>
    api.post('/user/login', data),
  register: (data: { username: string; password: string; qq_id?: string }) =>
    api.post('/user/register', data),
  qqLogin: (data: { qq_id: string; verify_code?: string }) =>
    api.post('/user/qq/login', data),
  getCurrentUser: () => api.get('/user/me'),
  getQuota: () => api.get('/user/quota'),
  resetApiKey: () => api.post('/user/api-key/reset'),
};

// 股票相关 API
export const stockApi = {
  getQuote: (data: { stock_code: string; fields?: string[] }) =>
    api.post('/quote', data),
  getKline: (data: {
    stock_list: string[];
    period?: string;
    count?: number;
    dividend_type?: string;
  }) => api.post('/kline', data),
  getStockInfo: (data: { stock_list: string[] }) =>
    api.post('/stock/info', data),
};

// 选股相关 API
export const screenerApi = {
  screen: (data: { conditions: any[] }) => api.post('/screen', data),
  quickBacktest: (data: { strategy: string; stock_code: string }) =>
    api.post('/backtest', data),
};

// 板块相关 API
export const blockApi = {
  getFlow: (data: { block_codes: string[]; block_type?: string }) =>
    api.post('/block/flow', data),
  getHotBlocks: () => api.get('/block/hot'),
};

// AI 选股 API
export const aiApi = {
  select: (data: {
    stock_pool?: string[];
    model_type?: string;
    top_n?: number;
  }) => api.post('/ai/select', data),
};

// 健康检查 API
export const healthApi = {
  getHealth: () => api.get('/health'),
};
