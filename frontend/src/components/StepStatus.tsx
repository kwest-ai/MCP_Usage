import React from 'react';
import { CheckCircle, XCircle, Clock, Loader2, Play } from 'lucide-react';
import type { StepStatus } from '@/types';

interface StepStatusIconProps {
  status: StepStatus;
  isRunning?: boolean;
  className?: string;
}

export const StepStatusIcon: React.FC<StepStatusIconProps> = ({ 
  status, 
  isRunning = false, 
  className = "w-5 h-5" 
}) => {
  if (isRunning && status === 'RUNNING') {
    return <Loader2 className={`${className} text-blue-500 animate-spin`} />;
  }

  switch (status) {
    case 'PASSED':
      return <CheckCircle className={`${className} text-green-500`} />;
    case 'FAILED':
      return <XCircle className={`${className} text-red-500`} />;
    case 'RUNNING':
      return <Play className={`${className} text-blue-500`} />;
    case 'QUEUED':
      return <Clock className={`${className} text-gray-400`} />;
    default:
      return <Clock className={`${className} text-gray-300`} />;
  }
};

interface StepStatusBadgeProps {
  status: StepStatus;
  isRunning?: boolean;
}

export const StepStatusBadge: React.FC<StepStatusBadgeProps> = ({ status, isRunning = false }) => {
  const getStatusStyle = () => {
    switch (status) {
      case 'PASSED':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'FAILED':
        return 'bg-red-100 text-red-800 border-red-200';
      case 'RUNNING':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'QUEUED':
        return 'bg-gray-100 text-gray-600 border-gray-200';
      default:
        return 'bg-gray-50 text-gray-500 border-gray-200';
    }
  };

  return (
    <span className={`inline-flex items-center gap-1 px-2 py-1 text-xs font-medium rounded-full border ${getStatusStyle()}`}>
      <StepStatusIcon status={status} isRunning={isRunning} className="w-3 h-3" />
      {status.charAt(0).toUpperCase() + status.slice(1).toLowerCase()}
    </span>
  );
};