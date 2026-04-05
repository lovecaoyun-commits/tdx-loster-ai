import { create } from 'zustand';

interface User {
  id: number;
  username: string;
  qq_id?: string;
  role: string;
  api_key: string;
  quota: {
    daily_calls: number;
    daily_backtests: number;
  };
  usage: {
    used_calls_today: number;
    used_backtests_today: number;
  };
}

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  login: (token: string, user: User) => void;
  logout: () => void;
  updateUser: (user: User) => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: localStorage.getItem('token'),
  isAuthenticated: !!localStorage.getItem('token'),
  login: (token, user) => {
    localStorage.setItem('token', token);
    set({ token, user, isAuthenticated: true });
  },
  logout: () => {
    localStorage.removeItem('token');
    set({ token: null, user: null, isAuthenticated: false });
  },
  updateUser: (user) => set({ user }),
}));
