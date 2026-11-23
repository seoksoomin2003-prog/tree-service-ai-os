import axios from 'axios';

const isServer = typeof window === 'undefined';
const API_BASE_URL = isServer
  ? process.env.NEXT_SERVER_API_URL || 'http://api:4000/api/v1'
  : process.env.NEXT_PUBLIC_API_URL || 'http://localhost:4000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true, // Allow cookies to be sent across ports/origins
});

apiClient.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const protocol = window.location.protocol;
    const hostname = window.location.hostname;
    config.baseURL = `${protocol}//${hostname}:4000/api/v1`;
  }
  return config;
});


function isPublicRoute(pathname: string): boolean {
  // Normalize pathname by removing locale prefix (e.g. /en-US/auth/login -> /auth/login)
  const cleanPath = pathname.replace(/^\/[a-zA-Z]{2}(?:-[a-zA-Z]{2})?(\/|$)/, '/').replace(/\/$/, '') || '/';
  
  // Public paths list
  const publicPaths = [
    '/',
    '/contact',
    '/pricing',
    '/terms',
    '/privacy',
    '/cookies',
    '/compare',
    '/solutions',
    '/features',
    '/faq',
  ];
  
  if (publicPaths.includes(cleanPath)) {
    return true;
  }
  
  // Any path starting with /auth/ is public
  if (cleanPath.startsWith('/auth/')) {
    return true;
  }
  
  return false;
}

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      if (typeof window !== 'undefined') {
        localStorage.removeItem('tenant_id');
        localStorage.removeItem('user_data');
        if (!isPublicRoute(window.location.pathname)) {
          const localeMatch = window.location.pathname.match(/^\/([a-z]{2}-[a-z]{2})(?:\/|$)/i);
          const localePrefix = localeMatch ? `/${localeMatch[1]}` : '/en-US';
          window.location.href = `${localePrefix}/auth/login`;
        }
      }
    }
    return Promise.reject(error);
  }
);
