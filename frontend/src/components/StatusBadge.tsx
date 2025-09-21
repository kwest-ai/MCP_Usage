import React from 'react';
import { cn } from '@/lib/utils';
import { formatRunStatus } from '@/utils/formatters';
import { RunStatus } from '@/types';

interface StatusBadgeProps {
  status: RunStatus;
  className?: string;
  showIcon?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  className,
  showIcon = true,
  size = 'md'
}) => {
  const statusInfo = formatRunStatus(status);
  
  const sizeClasses = {
    sm: 'px-2 py-1 text-xs',
    md: 'px-3 py-1 text-sm',
    lg: 'px-4 py-2 text-base'
  };

  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full font-medium',
        sizeClasses[size],
        statusInfo.color,
        statusInfo.bgColor,
        className
      )}
    >
      {showIcon && (
        <span className="mr-1" role="img" aria-label={statusInfo.label}>
          {statusInfo.icon}
        </span>
      )}
      {statusInfo.label}
    </span>
  );
};

export default StatusBadge;