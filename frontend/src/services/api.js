/**
 * API Client for TextWise Backend.
 * Handles JWT authentication headers, request formatting, and response parsing.
 */

const API_BASE = '/api';

function getAuthHeader() {
  const token = localStorage.getItem('textwise_token');
  return token ? { 'Authorization': `Bearer ${token}` } : {};
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const headers = {
    ...getAuthHeader(),
    ...options.headers,
  };

  // If body is FormData, don't set Content-Type header so browser sets multipart boundary
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401 && localStorage.getItem('textwise_token')) {
    // Session expired or invalid
    localStorage.removeItem('textwise_token');
    localStorage.removeItem('textwise_user');
    window.dispatchEvent(new Event('auth-changed'));
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const errorMsg = data.detail || (data.message) || `Request failed with status ${response.status}`;
    const err = new Error(errorMsg);
    err.status = response.status;
    err.data = data;
    throw err;
  }

  return data;
}

export const api = {
  // Auth
  auth: {
    register: (payload) => request('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
    login: (payload) => request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
    getMe: () => request('/auth/me'),
    updateProfile: (payload) => request('/auth/profile', { method: 'PUT', body: JSON.stringify(payload) }),
    changePassword: (payload) => request('/auth/change-password', { method: 'POST', body: JSON.stringify(payload) }),
    forgotPassword: (payload) => request('/auth/forgot-password', { method: 'POST', body: JSON.stringify(payload) }),
    resetPassword: (payload) => request('/auth/reset-password', { method: 'POST', body: JSON.stringify(payload) }),
    logout: () => request('/auth/logout', { method: 'POST' }),
  },

  // Writing & DAA Tools
  tools: {
    checkSimilarity: (payload) => request('/tools/similarity-check', { method: 'POST', body: JSON.stringify(payload) }),
    checkPlagiarism: (payload) => request('/tools/plagiarism-check', { method: 'POST', body: JSON.stringify(payload) }),
    checkGrammar: (text, options = {}) => request('/tools/grammar-check', { method: 'POST', body: JSON.stringify({ text, ...options }) }),
    paraphrase: (text, mode, options = {}) => request('/tools/paraphraser', { method: 'POST', body: JSON.stringify({ text, mode, ...options }) }),
    detectAI: (text) => request('/tools/ai-detector', { method: 'POST', body: JSON.stringify({ text }) }),
    humanizeAI: (text, style, options = {}) => request('/tools/ai-humanizer', { method: 'POST', body: JSON.stringify({ text, style, ...options }) }),
    extractFileText: (file) => {
      const formData = new FormData();
      formData.append('file', file);
      return request('/tools/extract-text', { method: 'POST', body: formData });
    },
    getBenchmark: (sizes = '20,50,100,200,400') => request(`/tools/algorithm-benchmark?sizes=${sizes}`),
  },

  // History
  history: {
    list: (toolType = '') => request(`/history${toolType ? `?tool_type=${toolType}` : ''}`),
    getDetail: (id) => request(`/history/${id}`),
    delete: (id) => request(`/history/${id}`, { method: 'DELETE' }),
    clearAll: () => request('/history', { method: 'DELETE' }),
  }
};
