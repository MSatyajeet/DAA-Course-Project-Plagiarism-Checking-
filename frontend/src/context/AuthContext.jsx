import React, { createContext, useContext, useState, useEffect } from 'react';
import { api } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const stored = localStorage.getItem('textwise_user');
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('textwise_token') || null);
  const [loading, setLoading] = useState(true);

  // Sync with token changes across tabs or 401 events
  useEffect(() => {
    const handleAuthChange = () => {
      setToken(localStorage.getItem('textwise_token'));
      try {
        const stored = localStorage.getItem('textwise_user');
        setUser(stored ? JSON.parse(stored) : null);
      } catch {
        setUser(null);
      }
    };

    window.addEventListener('auth-changed', handleAuthChange);
    return () => window.removeEventListener('auth-changed', handleAuthChange);
  }, []);

  // Verify current user on initial load
  useEffect(() => {
    async function loadUser() {
      if (token) {
        try {
          const profile = await api.auth.getMe();
          setUser(profile);
          localStorage.setItem('textwise_user', JSON.stringify(profile));
        } catch (err) {
          localStorage.removeItem('textwise_token');
          localStorage.removeItem('textwise_user');
          setToken(null);
          setUser(null);
        }
      }
      setLoading(false);
    }
    loadUser();
  }, [token]);

  const login = async (email, password) => {
    const data = await api.auth.login({ email, password });
    localStorage.setItem('textwise_token', data.access_token);
    localStorage.setItem('textwise_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (fullName, email, password) => {
    const data = await api.auth.register({ full_name: fullName, email, password });
    localStorage.setItem('textwise_token', data.access_token);
    localStorage.setItem('textwise_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      if (token) {
        await api.auth.logout();
      }
    } catch {
      // Ignored
    } finally {
      localStorage.removeItem('textwise_token');
      localStorage.removeItem('textwise_user');
      setToken(null);
      setUser(null);
    }
  };

  const updateProfile = async (fullName) => {
    const updated = await api.auth.updateProfile({ full_name: fullName });
    setUser(updated);
    localStorage.setItem('textwise_user', JSON.stringify(updated));
    return updated;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token && !!user,
        loading,
        login,
        register,
        logout,
        updateProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
