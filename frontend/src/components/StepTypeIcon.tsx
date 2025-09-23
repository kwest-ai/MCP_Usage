import React from 'react';
import { 
  Navigation, 
  MousePointer2, 
  Type, 
  Camera, 
  ArrowLeft, 
  Upload, 
  Move, 
  Hand, 
  ChevronDown, 
  Clock, 
  Eye,
  Monitor,
  Keyboard,
  Search,
  X,
  Compass,
  Target,
  Edit3,
  Image,
  RotateCcw,
  FileUp,
  Grab,
  MousePointer,
  List,
  Timer,
  KeyRound,
  XCircle,
  Maximize,
  Code,
  Zap
} from 'lucide-react';

export type StepActionType = 
  | 'browser_navigate' 
  | 'browser_click' 
  | 'browser_type' 
  | 'browser_snapshot' 
  | 'browser_take_screenshot'
  | 'browser_navigate_back'
  | 'browser_file_upload'
  | 'browser_drag'
  | 'browser_hover'
  | 'browser_select_option'
  | 'browser_wait_for'
  | 'browser_press_key'
  | 'browser_close'
  | 'browser_resize'
  | 'browser_evaluate'
  | 'instruction';

interface StepTypeIconProps {
  action: StepActionType;
  className?: string;
}

interface StepTypeInfo {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  description: string;
  color: string;
  bgColor: string;
  category: 'navigation' | 'interaction' | 'input' | 'capture' | 'wait' | 'control';
}

const stepTypeMap: Record<StepActionType, StepTypeInfo> = {
  browser_navigate: {
    icon: Compass,
    label: 'Navigate',
    description: 'Navigate to URL',
    color: 'text-blue-600',
    bgColor: 'bg-blue-100',
    category: 'navigation'
  },
  browser_click: {
    icon: Target,
    label: 'Click',
    description: 'Click element',
    color: 'text-indigo-600',
    bgColor: 'bg-indigo-100',
    category: 'interaction'
  },
  browser_type: {
    icon: Edit3,
    label: 'Type',
    description: 'Enter text',
    color: 'text-emerald-600',
    bgColor: 'bg-emerald-100',
    category: 'input'
  },
  browser_snapshot: {
    icon: Eye,
    label: 'Snapshot',
    description: 'Capture page state',
    color: 'text-orange-600',
    bgColor: 'bg-orange-100',
    category: 'capture'
  },
  browser_take_screenshot: {
    icon: Image,
    label: 'Screenshot',
    description: 'Take screenshot',
    color: 'text-pink-600',
    bgColor: 'bg-pink-100',
    category: 'capture'
  },
  browser_navigate_back: {
    icon: RotateCcw,
    label: 'Go Back',
    description: 'Navigate back',
    color: 'text-slate-600',
    bgColor: 'bg-slate-100',
    category: 'navigation'
  },
  browser_file_upload: {
    icon: FileUp,
    label: 'Upload',
    description: 'Upload file',
    color: 'text-violet-600',
    bgColor: 'bg-violet-100',
    category: 'input'
  },
  browser_drag: {
    icon: Grab,
    label: 'Drag',
    description: 'Drag & drop',
    color: 'text-purple-600',
    bgColor: 'bg-purple-100',
    category: 'interaction'
  },
  browser_hover: {
    icon: MousePointer,
    label: 'Hover',
    description: 'Hover element',
    color: 'text-cyan-600',
    bgColor: 'bg-cyan-100',
    category: 'interaction'
  },
  browser_select_option: {
    icon: List,
    label: 'Select',
    description: 'Select option',
    color: 'text-teal-600',
    bgColor: 'bg-teal-100',
    category: 'input'
  },
  browser_wait_for: {
    icon: Timer,
    label: 'Wait',
    description: 'Wait for condition',
    color: 'text-amber-600',
    bgColor: 'bg-amber-100',
    category: 'wait'
  },
  browser_press_key: {
    icon: KeyRound,
    label: 'Press Key',
    description: 'Press keyboard key',
    color: 'text-lime-600',
    bgColor: 'bg-lime-100',
    category: 'input'
  },
  browser_close: {
    icon: XCircle,
    label: 'Close',
    description: 'Close browser',
    color: 'text-red-600',
    bgColor: 'bg-red-100',
    category: 'control'
  },
  browser_resize: {
    icon: Maximize,
    label: 'Resize',
    description: 'Resize window',
    color: 'text-gray-600',
    bgColor: 'bg-gray-100',
    category: 'control'
  },
  browser_evaluate: {
    icon: Code,
    label: 'Execute',
    description: 'Run JavaScript',
    color: 'text-rose-600',
    bgColor: 'bg-rose-100',
    category: 'control'
  },
  instruction: {
    icon: Zap,
    label: 'AI Instruction',
    description: 'Natural language',
    color: 'text-yellow-600',
    bgColor: 'bg-yellow-100',
    category: 'input'
  }
};

export const StepTypeIcon: React.FC<StepTypeIconProps> = ({ action, className = "w-5 h-5" }) => {
  const stepInfo = stepTypeMap[action] || stepTypeMap.instruction;
  const IconComponent = stepInfo.icon;
  
  return <IconComponent className={`${className} ${stepInfo.color}`} />;
};

export const getStepTypeInfo = (action: StepActionType): StepTypeInfo => {
  return stepTypeMap[action] || stepTypeMap.instruction;
};

export const StepTypeBadge: React.FC<{ 
  action: StepActionType; 
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
}> = ({ action, size = 'md', showLabel = true }) => {
  const stepInfo = getStepTypeInfo(action);
  const IconComponent = stepInfo.icon;
  
  const sizeClasses = {
    sm: 'w-6 h-6 p-1',
    md: 'w-8 h-8 p-1.5',
    lg: 'w-10 h-10 p-2'
  };
  
  const iconSizes = {
    sm: 'w-4 h-4',
    md: 'w-5 h-5',
    lg: 'w-6 h-6'
  };
  
  return (
    <div className="flex items-center gap-2">
      <div className={`${sizeClasses[size]} ${stepInfo.bgColor} rounded-lg flex items-center justify-center`}>
        <IconComponent className={`${iconSizes[size]} ${stepInfo.color}`} />
      </div>
      {showLabel && (
        <div className="flex flex-col">
          <span className="text-sm font-medium text-gray-900">{stepInfo.label}</span>
          <span className="text-xs text-gray-500">{stepInfo.description}</span>
        </div>
      )}
    </div>
  );
};