import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Dashboard API
export const dashboardApi = {
  getMetrics: () => apiClient.get('/dashboard/metrics'),
  getActivity: (limit = 50) => apiClient.get('/dashboard/activity', { params: { limit } }),
};

// User API
export const userApi = {
  search: (query: string, limit = 10) =>
    apiClient.get('/user/search', { params: { q: query, limit } }),
  getGraph: (userId: string, maxDepth = 5) => 
    apiClient.get(`/user/${userId}/graph`, { params: { max_depth: maxDepth } }),
  getRewards: (userId: string) => apiClient.get(`/user/${userId}/rewards`),
  create: (data: { email: string; username: string; referrer_id?: string }) =>
    apiClient.post('/user', data),
};

// Referral API
export const referralApi = {
  claim: (data: { new_user_id: string; referrer_code: string }) =>
    apiClient.post('/referral/claim', data),
};

// Fraud API
export const fraudApi = {
  getFlags: (params?: { flag_type?: string; severity?: string }) =>
    apiClient.get('/fraud/flags', { params }),
  getStats: () => apiClient.get('/fraud/stats'),
};

export default apiClient;
