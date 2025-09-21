import { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import { apiClient } from '@/lib/api';

interface User {
  id: string;
  email: string;
  name: string;
  role: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

interface LoginResponse {
  token: string;
  user: User;
}

export const useAuth = () => {
  const [authState, setAuthState] = useState<AuthState>({
    user: null,
    token: null,
    isAuthenticated: false,
    isLoading: true,
  });

  const router = useRouter();

  // Check for existing token on mount
  useEffect(() => {
    const token = localStorage.getItem('auth_token');
    const userStr = localStorage.getItem('auth_user');

    if (token && userStr) {
      try {
        const user = JSON.parse(userStr);
        setAuthState({
          user,
          token,
          isAuthenticated: true,
          isLoading: false,
        });
      } catch (error) {
        // Invalid stored data, clear it
        localStorage.removeItem('auth_token');
        localStorage.removeItem('auth_user');
        setAuthState(prev => ({ ...prev, isLoading: false }));
      }
    } else {
      setAuthState(prev => ({ ...prev, isLoading: false }));
    }
  }, []);

  // Login function
  const login = async (email: string, password: string) => {
    try {
      const response = await apiClient.post<LoginResponse>('/auth/login', { email, password });
      const { token, user } = response;

      // Store auth data
      localStorage.setItem('auth_token', token);
      localStorage.setItem('auth_user', JSON.stringify(user));

      setAuthState({
        user,
        token,
        isAuthenticated: true,
        isLoading: false,
      });

      return { success: true };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Login failed',
      };
    }
  };

  // Register function
  const register = async (email: string, password: string, name: string) => {
    try {
      const response = await apiClient.post<LoginResponse>('/auth/register', { email, password, name });
      const { token, user } = response;

      // Store auth data
      localStorage.setItem('auth_token', token);
      localStorage.setItem('auth_user', JSON.stringify(user));

      setAuthState({
        user,
        token,
        isAuthenticated: true,
        isLoading: false,
      });

      return { success: true };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Registration failed',
      };
    }
  };

  // Logout function
  const logout = async () => {
    try {
      // Call logout endpoint to invalidate token on server
      if (authState.token) {
        await apiClient.post<void>('/auth/logout');
      }
    } catch (error) {
      console.error('Logout API call failed:', error);
    } finally {
      // Always clear local storage and state
      localStorage.removeItem('auth_token');
      localStorage.removeItem('auth_user');
      
      setAuthState({
        user: null,
        token: null,
        isAuthenticated: false,
        isLoading: false,
      });

      // Redirect to login page
      router.push('/login');
    }
  };

  // Refresh user data
  const refreshUser = async () => {
    if (!authState.token) return;

    try {
      const user = await apiClient.get<User>('/auth/me');
      
      localStorage.setItem('auth_user', JSON.stringify(user));
      setAuthState(prev => ({ ...prev, user }));
      
      return { success: true };
    } catch (error) {
      // Token might be expired, logout user
      logout();
      return {
        success: false,
        error: 'Session expired',
      };
    }
  };

  // Change password
  const changePassword = async (currentPassword: string, newPassword: string) => {
    try {
      await apiClient.post<void>('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      });

      return { success: true };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Password change failed',
      };
    }
  };

  // Reset password request
  const requestPasswordReset = async (email: string) => {
    try {
      await apiClient.post<void>('/auth/forgot-password', { email });
      return { success: true };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Password reset request failed',
      };
    }
  };

  // Reset password with token
  const resetPassword = async (token: string, newPassword: string) => {
    try {
      await apiClient.post<void>('/auth/reset-password', {
        token,
        password: newPassword,
      });

      return { success: true };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Password reset failed',
      };
    }
  };

  return {
    ...authState,
    login,
    register,
    logout,
    refreshUser,
    changePassword,
    requestPasswordReset,
    resetPassword,
  };
};

// Hook for protecting routes
export const useAuthGuard = (redirectTo = '/login') => {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push(redirectTo);
    }
  }, [isAuthenticated, isLoading, router, redirectTo]);

  return { isAuthenticated, isLoading };
};

// Hook for role-based access
export const useRoleGuard = (allowedRoles: string[], redirectTo = '/') => {
  const { user, isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  const hasAccess = isAuthenticated && user && allowedRoles.includes(user.role);

  useEffect(() => {
    if (!isLoading && isAuthenticated && !hasAccess) {
      router.push(redirectTo);
    }
  }, [isAuthenticated, isLoading, hasAccess, router, redirectTo]);

  return { hasAccess, isLoading };
};