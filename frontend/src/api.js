// ── src/api.js ─────────────────────────────────────────────────────────────
// Central API client — all calls to the FastAPI backend go through here.
// ──────────────────────────────────────────────────────────────────────────

import axios from 'axios';

// In production, Nginx serves the frontend and reverse-proxies /api to the
// backend on the same host — relative paths mean it works on any domain/IP
// without a rebuild. Local dev overrides this to hit uvicorn directly.
const BASE = process.env.REACT_APP_API_BASE ||
  (process.env.NODE_ENV === 'development' ? 'http://localhost:8000' : '');

const api = axios.create({ baseURL: BASE });

// Attach the logged-in user's token to every request — the backend now
// requires it for any endpoint scoped to a user_id.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// An expired token must not leave the UI looking logged in while every API
// request fails. Keep non-auth preferences such as the selected theme.
api.interceptors.response.use(
  response => response,
  error => {
    const isAuthRequest = /\/api\/(login|register|auth\/google)$/.test(error.config?.url || '');
    if (error.response?.status === 401 && !isAuthRequest) {
      ['token', 'user_id', 'name'].forEach(key => localStorage.removeItem(key));
      if (window.location.pathname !== '/login') window.location.assign('/login');
    }
    return Promise.reject(error);
  }
);

// Auth
export const register    = (data)       => api.post('/api/register', data);
export const login       = (data)       => api.post('/api/login', data);
export const googleLogin = (credential) => api.post('/api/auth/google', { credential });
export const forgotPassword = (email) => api.post('/api/forgot-password', { email });
export const resetPassword = (token, password) => api.post('/api/reset-password', { token, password });

// Roles
export const getRoles = ()        => api.get('/api/roles');

// Analysis
export const getSkillGap = (data) => api.post('/api/skill-gap', data);
export const getRoadmap   = (data) => api.post('/api/roadmap', data);
export const getCourses   = (data) => api.post('/api/courses', data);
export const compareRoles = (data) => api.post('/api/compare', data);
export const getOverview  = (data) => api.post('/api/overview', data);
export const hiddenRoles  = (data) => api.post('/api/hidden-roles', data);
export const predictRoleFamily = (data) => api.post('/api/predict-role-family', data);
export const getSkillRoi  = (data) => api.post('/api/skill-roi', data);
export const getJobDemand   = (data) => api.post('/api/job-demand', data);
export const getJobPostings = (data) => api.post('/api/job-postings', data);

// Resume
export const uploadResume = (file, targetRole = '') => {
  const form = new FormData();
  form.append('file', file);
  if (targetRole) form.append('target_role', targetRole);
  return api.post('/api/upload-resume', form, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};
export const analyzeProjects = (data) => api.post('/api/analyze-projects', data);
export const sendFeedback = (data) => api.post('/api/feedback', data);

// History
export const saveAnalysis  = (data)   => api.post('/api/save', data);
export const getHistory    = (userId) => api.get(`/api/history/${userId}`);
export const getProfile    = (userId) => api.get(`/api/profile/${userId}`);

// Checklist
export const getChecklist    = (userId, role) =>
  api.get(`/api/checklist/${userId}?target_role=${encodeURIComponent(role)}`);
export const getAllChecklist = (userId) => api.get(`/api/checklist/${userId}`);
export const updateChecklist = (data) => api.post('/api/checklist', data);
export const initChecklist   = (data) => api.post('/api/checklist/bulk', data);

// Chat
export const sendChat  = (data) => api.post('/api/chat', data);
export const resetChat = (sessionId) => api.post('/api/chat/reset', { session_id: sessionId });
