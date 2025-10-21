import axios from 'axios';

// Create axios instance with default config
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('accessToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const refreshToken = localStorage.getItem('refreshToken');
        if (refreshToken) {
          const response = await axios.post(
            `${process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1'}/auth/refresh`,
            {},
            {
              headers: {
                Authorization: `Bearer ${refreshToken}`,
              },
            }
          );

          const { access_token } = response.data;
          localStorage.setItem('accessToken', access_token);

          // Retry original request with new token
          originalRequest.headers.Authorization = `Bearer ${access_token}`;
          return api(originalRequest);
        }
      } catch (refreshError) {
        // Refresh failed, redirect to login
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: (credentials: { email: string; password: string }) =>
    api.post('/auth/login', credentials),
  
  register: (userData: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
  }) => api.post('/auth/register', userData),
  
  getProfile: () => api.get('/auth/profile'),
  
  updateProfile: (profileData: any) => api.put('/auth/profile', profileData),
  
  changePassword: (passwordData: {
    current_password: string;
    new_password: string;
  }) => api.post('/auth/change-password', passwordData),
  
  logout: () => api.post('/auth/logout'),
  
  getApiKeys: () => api.get('/auth/api-keys'),
  
  createApiKey: (keyData: { name: string; permissions?: string[] }) =>
    api.post('/auth/api-keys', keyData),
  
  deleteApiKey: (keyId: string) => api.delete(`/auth/api-keys/${keyId}`),
};

// Documents API
export const documentsAPI = {
  getDocuments: (params?: any) => api.get('/documents', { params }),
  
  getDocument: (id: string) => api.get(`/documents/${id}`),
  
  uploadDocument: (formData: FormData) =>
    api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }),
  
  downloadDocument: (id: string) =>
    api.get(`/documents/${id}/download`, { responseType: 'blob' }),
  
  deleteDocument: (id: string) => api.delete(`/documents/${id}`),
  
  updateDocumentMetadata: (id: string, metadata: any) =>
    api.put(`/documents/${id}/metadata`, metadata),
  
  getDocumentTypes: () => api.get('/documents/types'),
  
  getDocumentStats: () => api.get('/documents/stats'),
};

// Verifications API
export const verificationsAPI = {
  getVerifications: (params?: any) => api.get('/verification', { params }),
  
  getVerification: (id: string) => api.get(`/verification/${id}`),
  
  startVerification: (verificationData: {
    verification_type: string;
    document_id?: string;
    metadata?: any;
  }) => api.post('/verification/start', verificationData),
  
  getVerificationStatus: (id: string) => api.get(`/verification/${id}/status`),
  
  getVerificationResults: (id: string) => api.get(`/verification/${id}/results`),
  
  reprocessVerification: (id: string) => api.post(`/verification/${id}/reprocess`),
  
  getVerificationStats: () => api.get('/verification/stats'),
  
  getVerificationTypes: () => api.get('/verification/types'),
};

// Blockchain API
export const blockchainAPI = {
  getBlockchainStatus: () => api.get('/blockchain/status'),
  
  getUserRegistrations: () => api.get('/blockchain/user-registrations'),
  
  getVerificationBlockchainInfo: (id: string) =>
    api.get(`/blockchain/verification/${id}/blockchain-info`),
  
  verifyOnChain: (id: string) => api.post(`/blockchain/verify-on-chain/${id}`),
  
  registerWallet: (walletData: { wallet_address: string }) =>
    api.post('/blockchain/register-wallet', walletData),
  
  getNetworkStats: () => api.get('/blockchain/network-stats'),
  
  uploadToIPFS: (data: any) => api.post('/blockchain/ipfs/upload', { data }),
  
  getFromIPFS: (hash: string) => api.get(`/blockchain/ipfs/${hash}`),
};

// Admin API
export const adminAPI = {
  getDashboard: () => api.get('/admin/dashboard'),
  
  getAllUsers: (params?: any) => api.get('/admin/users', { params }),
  
  getUserDetails: (userId: string) => api.get(`/admin/users/${userId}`),
  
  updateUserStatus: (userId: string, statusData: any) =>
    api.put(`/admin/users/${userId}/status`, statusData),
  
  getPendingReviews: (params?: any) => api.get('/admin/verifications/pending-review', { params }),
  
  reviewVerification: (id: string, reviewData: {
    approved: boolean;
    notes: string;
  }) => api.post(`/admin/verifications/${id}/review`, reviewData),
  
  getSystemStats: () => api.get('/admin/system/stats'),
  
  getSystemHealth: () => api.get('/admin/system/health'),
  
  getSystemLogs: (params?: any) => api.get('/admin/logs', { params }),
};

// Health check API
export const healthAPI = {
  getHealth: () => api.get('/health'),
  getInfo: () => api.get('/info'),
};

export default api;