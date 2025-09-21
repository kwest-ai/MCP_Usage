import { format, formatDistance, formatRelative } from 'date-fns';
import { RunStatus } from '@/types';

// Date formatting utilities
export const formatDate = (date: string | Date, formatStr: string = 'PPp'): string => {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  return format(dateObj, formatStr);
};

export const formatRelativeDate = (date: string | Date): string => {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  return formatRelative(dateObj, new Date());
};

export const formatTimeAgo = (date: string | Date): string => {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  return formatDistance(dateObj, new Date(), { addSuffix: true });
};

// Duration formatting
export const formatDuration = (ms: number): string => {
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);

  if (hours > 0) {
    return `${hours}h ${minutes % 60}m ${seconds % 60}s`;
  } else if (minutes > 0) {
    return `${minutes}m ${seconds % 60}s`;
  } else {
    return `${seconds}s`;
  }
};

// Status formatting
export const formatRunStatus = (status: RunStatus): {
  label: string;
  color: string;
  bgColor: string;
  icon: string;
} => {
  switch (status) {
    case 'queued':
      return {
        label: 'Queued',
        color: 'text-gray-600',
        bgColor: 'bg-gray-100',
        icon: '⏳'
      };
    case 'running':
      return {
        label: 'Running',
        color: 'text-blue-600',
        bgColor: 'bg-blue-100',
        icon: '▶️'
      };
    case 'passed':
      return {
        label: 'Passed',
        color: 'text-green-600',
        bgColor: 'bg-green-100',
        icon: '✅'
      };
    case 'failed':
      return {
        label: 'Failed',
        color: 'text-red-600',
        bgColor: 'bg-red-100',
        icon: '❌'
      };
    case 'cancelled':
      return {
        label: 'Cancelled',
        color: 'text-yellow-600',
        bgColor: 'bg-yellow-100',
        icon: '⚠️'
      };
    default:
      return {
        label: 'Unknown',
        color: 'text-gray-600',
        bgColor: 'bg-gray-100',
        icon: '❓'
      };
  }
};

// File size formatting
export const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 Bytes';

  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));

  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

// URL utilities
export const buildUrl = (base: string, path: string, params?: Record<string, any>): string => {
  const url = new URL(path, base);
  
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        url.searchParams.set(key, String(value));
      }
    });
  }

  return url.toString();
};

// Error message extraction
export const getErrorMessage = (error: any): string => {
  if (typeof error === 'string') return error;
  if (error?.message) return error.message;
  if (error?.response?.data?.message) return error.response.data.message;
  if (error?.response?.data?.error) return error.response.data.error;
  return 'An unexpected error occurred';
};

// Success rate calculation
export const calculateSuccessRate = (runs: { status: RunStatus }[]): number => {
  if (runs.length === 0) return 0;
  
  const passedRuns = runs.filter(run => run.status === 'passed').length;
  return Math.round((passedRuns / runs.length) * 100);
};

// Text truncation
export const truncateText = (text: string, maxLength: number): string => {
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength - 3) + '...';
};

// Color utilities for charts and visualizations
export const getStatusColor = (status: RunStatus): string => {
  const statusColors = {
    queued: '#6B7280',
    running: '#3B82F6',
    passed: '#10B981',
    failed: '#EF4444',
    cancelled: '#F59E0B'
  };
  return statusColors[status] || statusColors.queued;
};

// Debounce utility
export const debounce = <T extends (...args: any[]) => any>(
  func: T,
  wait: number
): ((...args: Parameters<T>) => void) => {
  let timeout: NodeJS.Timeout;
  
  return (...args: Parameters<T>) => {
    clearTimeout(timeout);
    timeout = setTimeout(() => func(...args), wait);
  };
};

// Local storage utilities with error handling
export const storage = {
  get: (key: string, defaultValue: any = null) => {
    try {
      if (typeof window === 'undefined') return defaultValue;
      const item = localStorage.getItem(key);
      return item ? JSON.parse(item) : defaultValue;
    } catch {
      return defaultValue;
    }
  },
  
  set: (key: string, value: any) => {
    try {
      if (typeof window === 'undefined') return;
      localStorage.setItem(key, JSON.stringify(value));
    } catch (error) {
      console.error('Failed to save to localStorage:', error);
    }
  },
  
  remove: (key: string) => {
    try {
      if (typeof window === 'undefined') return;
      localStorage.removeItem(key);
    } catch (error) {
      console.error('Failed to remove from localStorage:', error);
    }
  }
};