import React from 'react';
import { useRunStream } from '@/hooks/useRuns';
import { formatTimeAgo } from '@/utils/formatters';
import { cn } from '@/lib/utils';
import { AuditEvent } from '@/types';

interface RunTimelineProps {
  runId: string;
  className?: string;
}

interface TimelineEventProps {
  event: AuditEvent;
  isLast: boolean;
}

const TimelineEvent: React.FC<TimelineEventProps> = ({ event, isLast }) => {
  const getEventIcon = (eventType: string) => {
    switch (eventType) {
      case 'step_started':
        return '🟡';
      case 'step_completed':
        return '✅';
      case 'step_failed':
        return '❌';
      case 'run_started':
        return '🏁';
      case 'run_completed':
        return '🎉';
      case 'run_failed':
        return '💥';
      default:
        return '📝';
    }
  };

  const getEventColor = (eventType: string) => {
    switch (eventType) {
      case 'step_started':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200';
      case 'step_completed':
      case 'run_completed':
        return 'text-green-600 bg-green-50 border-green-200';
      case 'step_failed':
      case 'run_failed':
        return 'text-red-600 bg-red-50 border-red-200';
      case 'run_started':
        return 'text-blue-600 bg-blue-50 border-blue-200';
      default:
        return 'text-gray-600 bg-gray-50 border-gray-200';
    }
  };

  return (
    <div className="relative">
      <div className="relative flex space-x-3">
        <div
          className={cn(
            'flex h-10 w-10 items-center justify-center rounded-full border-2',
            getEventColor(event.event_type)
          )}
        >
          <span className="text-lg">
            {getEventIcon(event.event_type)}
          </span>
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center space-x-2">
            <p className="text-sm font-medium text-gray-900">
              {formatEventMessage(event)}
            </p>
            <time className="text-xs text-gray-500">
              {formatTimeAgo(event.timestamp)}
            </time>
          </div>
          {event.message && (
            <p className="mt-1 text-sm text-gray-600">{event.message}</p>
          )}
          {event.data && Object.keys(event.data).length > 0 && (
            <details className="mt-2">
              <summary className="cursor-pointer text-xs text-gray-500 hover:text-gray-700">
                View details
              </summary>
              <pre className="mt-1 text-xs bg-gray-50 p-2 rounded border overflow-auto">
                {JSON.stringify(event.data, null, 2)}
              </pre>
            </details>
          )}
        </div>
      </div>
      {!isLast && (
        <div className="absolute left-5 top-10 -ml-px h-6 w-0.5 bg-gray-200" />
      )}
    </div>
  );
};

  const formatEventType = (event: AuditEvent): string => {
    if (typeof event.event_type === 'string') {
      return event.event_type.replace(/_/g, ' ').replace(/\b\w/g, (l: string) => l.toUpperCase());
    }
    return 'Unknown Event';
  };

  const formatEventMessage = (event: AuditEvent): string => {
    return formatEventType(event);
  };

export const RunTimeline: React.FC<RunTimelineProps> = ({ runId, className }) => {
  const { steps, runStatus, connectionStatus, error, retry } = useRunStream(runId);

  if (error) {
    return (
      <div className={cn('p-4 bg-red-50 border border-red-200 rounded-lg', className)}>
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="text-red-600">⚠️</span>
            <p className="text-sm text-red-800">
              {error}
            </p>
          </div>
          <button
            onClick={retry}
            className="px-3 py-1 text-xs bg-red-100 hover:bg-red-200 text-red-800 rounded border border-red-300 transition-colors"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  // Convert steps to event format for display
  const events = steps.map(step => ({
    id: `step-${step.stepIndex}`,
    run_id: runId,
    event_type: step.status,
    message: `Step ${step.stepIndex + 1}`,
    timestamp: step.timestamp.toISOString(),
    data: step.data
  })) as AuditEvent[];

  const getConnectionStatusDisplay = () => {
    switch (connectionStatus) {
      case 'connecting':
        return { icon: '🔄', text: 'Connecting...', color: 'text-yellow-600' };
      case 'connected':
        return { icon: '🟢', text: 'Live', color: 'text-green-600' };
      case 'disconnected':
        return { icon: '⚫', text: 'Disconnected', color: 'text-gray-600' };
      case 'error':
        return { icon: '🔴', text: 'Error', color: 'text-red-600' };
      default:
        return { icon: '⚫', text: 'Unknown', color: 'text-gray-600' };
    }
  };

  const connectionDisplay = getConnectionStatusDisplay();

  return (
    <div className={cn('space-y-4', className)}>
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-medium text-gray-900">Timeline</h3>
        <div className="flex items-center space-x-2">
          <div className={cn(
            'w-2 h-2 rounded-full',
            connectionStatus === 'connected' ? 'bg-green-400' : 'bg-gray-400'
          )} />
          <span className={cn('text-xs', connectionDisplay.color)}>
            {connectionDisplay.icon} {connectionDisplay.text}
          </span>
        </div>
      </div>

      {events.length === 0 ? (
        <div className="text-center py-8 bg-gray-50 border border-gray-200 rounded-lg">
          <div className="text-4xl mb-4">⏳</div>
          <h3 className="text-lg font-medium text-gray-900 mb-2">No events yet</h3>
          <p className="text-gray-600">Waiting for test execution to begin...</p>
        </div>
      ) : (
        <div className="flow-root">
          <ul className="space-y-6">
            {events.map((event, index) => (
              <li key={event.id || index}>
                <TimelineEvent 
                  event={event} 
                  isLast={index === events.length - 1} 
                />
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

export default RunTimeline;