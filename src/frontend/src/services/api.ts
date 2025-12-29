import axios from 'axios';

// Normalize base URL by removing any trailing slash
const normalizeBaseUrl = (url: string) => (url.endsWith('/') ? url.slice(0, -1) : url);

// Environment-aware API configuration
const getApiBaseUrl = () => {
  // Check for explicit environment variable
  if (process.env.REACT_APP_API_URL) {
    return normalizeBaseUrl(process.env.REACT_APP_API_URL);
  }
  
  // Determine environment-based URL
  const environment = process.env.NODE_ENV;
  const hostname = window.location.hostname;
  
  if (environment === 'production') {
    // Production - use same domain with /api/v1
    return normalizeBaseUrl(`${window.location.protocol}//${hostname}/api/v1`);
  } else if (hostname === 'localhost' || hostname === '127.0.0.1') {
    // Local development
    return normalizeBaseUrl('http://localhost:3001/api/v1');
  } else {
    // Development with custom hostname
    return normalizeBaseUrl('http://localhost:8000/api/v1');
  }
};

// Create axios instance with default config
const api = axios.create({
  baseURL: getApiBaseUrl(),
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Log the API URL for debugging
console.log('API Base URL:', api.defaults.baseURL);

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

// Create a lightweight client for refresh calls using the same base URL
const refreshClient = axios.create({
  baseURL: getApiBaseUrl(),
});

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
          const response = await refreshClient.post(
            '/auth/refresh',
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
  // Use trailing slash to avoid Flask redirect
  getDocuments: (params?: any) => api.get('/documents/', { params }),
  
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
  // Use trailing slash to avoid Flask redirect
  getVerifications: (params?: any) => api.get('/verification/', { params }),
  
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

  // Identity consent endpoints
  registerIdentity: (identity_hash_text?: string) =>
    api.post('/blockchain/identity/register', { identity_hash_text }),
  grantIdentityAccess: (payload: { institution_address: string; identity_hash_text?: string }) =>
    api.post('/blockchain/identity/grant', payload),
  revokeIdentityAccess: (payload: { institution_address: string; identity_hash_text?: string }) =>
    api.post('/blockchain/identity/revoke', payload),
  getIdentityAudit: (identity_hash_text?: string) =>
    api.get('/blockchain/identity/audit', { params: { identity_hash_text } }),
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