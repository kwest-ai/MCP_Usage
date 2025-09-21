import { z } from 'zod';
import { MCPTool } from '@/types';

// Step validation schemas
const NavigateArgsSchema = z.object({
  url: z.string().url('Please enter a valid URL'),
});

const FillByRoleArgsSchema = z.object({
  role: z.string().min(1, 'Role is required'),
  name: z.string().min(1, 'Name is required'),
  value: z.string().min(1, 'Value is required'),
});

const ClickByRoleArgsSchema = z.object({
  role: z.string().min(1, 'Role is required'),
  name: z.string().min(1, 'Name is required'),
});

const ExpectByRoleArgsSchema = z.object({
  role: z.string().min(1, 'Role is required'),
  name: z.string().min(1, 'Name is required'),
});

const ExpectURLArgsSchema = z.object({
  url: z.string().url('Please enter a valid URL'),
});

const SnapshotARIAArgsSchema = z.object({
  label: z.string().min(1, 'Label is required'),
});

// Tool validation mapping
const toolValidationMap = {
  navigate: NavigateArgsSchema,
  fillByRole: FillByRoleArgsSchema,
  clickByRole: ClickByRoleArgsSchema,
  expectByRole: ExpectByRoleArgsSchema,
  expectURL: ExpectURLArgsSchema,
  snapshotARIA: SnapshotARIAArgsSchema,
} as const;

// Validate a single MCP tool step
export const validateMCPTool = (tool: Partial<MCPTool>): {
  isValid: boolean;
  errors: Record<string, string>;
} => {
  if (!tool.tool) {
    return {
      isValid: false,
      errors: { tool: 'Tool type is required' },
    };
  }

  const schema = toolValidationMap[tool.tool as keyof typeof toolValidationMap];
  if (!schema) {
    return {
      isValid: false,
      errors: { tool: 'Invalid tool type' },
    };
  }

  try {
    schema.parse(tool.args);
    return { isValid: true, errors: {} };
  } catch (error) {
    if (error instanceof z.ZodError) {
      const errors: Record<string, string> = {};
      error.errors.forEach((err) => {
        const path = err.path.join('.');
        errors[path] = err.message;
      });
      return { isValid: false, errors };
    }
    return {
      isValid: false,
      errors: { general: 'Validation failed' },
    };
  }
};

// Validate an array of MCP tools
export const validateMCPTools = (tools: Partial<MCPTool>[]): {
  isValid: boolean;
  errors: Array<Record<string, string>>;
} => {
  const errors: Array<Record<string, string>> = [];
  let isValid = true;

  tools.forEach((tool, index) => {
    const validation = validateMCPTool(tool);
    errors[index] = validation.errors;
    if (!validation.isValid) {
      isValid = false;
    }
  });

  return { isValid, errors };
};

// Test name validation
export const validateTestName = (name: string): {
  isValid: boolean;
  error?: string;
} => {
  if (!name || name.trim().length === 0) {
    return { isValid: false, error: 'Test name is required' };
  }

  if (name.trim().length < 3) {
    return { isValid: false, error: 'Test name must be at least 3 characters long' };
  }

  if (name.trim().length > 100) {
    return { isValid: false, error: 'Test name must be less than 100 characters' };
  }

  // Check for valid characters (alphanumeric, spaces, hyphens, underscores)
  const validNameRegex = /^[a-zA-Z0-9\s\-_]+$/;
  if (!validNameRegex.test(name.trim())) {
    return { 
      isValid: false, 
      error: 'Test name can only contain letters, numbers, spaces, hyphens, and underscores' 
    };
  }

  return { isValid: true };
};

// URL validation
export const validateURL = (url: string): {
  isValid: boolean;
  error?: string;
} => {
  if (!url || url.trim().length === 0) {
    return { isValid: false, error: 'URL is required' };
  }

  try {
    new URL(url);
    return { isValid: true };
  } catch {
    return { isValid: false, error: 'Please enter a valid URL' };
  }
};

// Role validation for form elements
export const validateRole = (role: string): {
  isValid: boolean;
  error?: string;
} => {
  const validRoles = [
    'button', 'link', 'textbox', 'combobox', 'listbox', 'checkbox', 
    'radio', 'tab', 'tabpanel', 'dialog', 'alert', 'heading',
    'img', 'region', 'article', 'main', 'navigation', 'banner',
    'contentinfo', 'complementary', 'form', 'search'
  ];

  if (!role || role.trim().length === 0) {
    return { isValid: false, error: 'Role is required' };
  }

  if (!validRoles.includes(role.trim().toLowerCase())) {
    return { 
      isValid: false, 
      error: `Invalid role. Must be one of: ${validRoles.join(', ')}` 
    };
  }

  return { isValid: true };
};

// File upload validation
export const validateFile = (
  file: File,
  options: {
    maxSize?: number; // in bytes
    allowedTypes?: string[];
  } = {}
): {
  isValid: boolean;
  error?: string;
} => {
  const { maxSize = 10 * 1024 * 1024, allowedTypes = [] } = options; // Default 10MB

  if (!file) {
    return { isValid: false, error: 'File is required' };
  }

  if (file.size > maxSize) {
    const maxSizeMB = Math.round(maxSize / (1024 * 1024));
    return { 
      isValid: false, 
      error: `File size must be less than ${maxSizeMB}MB` 
    };
  }

  if (allowedTypes.length > 0 && !allowedTypes.includes(file.type)) {
    return { 
      isValid: false, 
      error: `File type must be one of: ${allowedTypes.join(', ')}` 
    };
  }

  return { isValid: true };
};

// Form validation helper
export const createValidator = <T>(
  validationFn: (value: T) => { isValid: boolean; error?: string }
) => {
  return (value: T) => {
    const result = validationFn(value);
    return result.isValid ? undefined : result.error;
  };
};

// Common validators
export const validators = {
  testName: createValidator(validateTestName),
  url: createValidator(validateURL),
  role: createValidator(validateRole),
  required: createValidator((value: any) => ({
    isValid: value !== undefined && value !== null && value !== '',
    error: 'This field is required',
  })),
  email: createValidator((email: string) => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return {
      isValid: emailRegex.test(email),
      error: 'Please enter a valid email address',
    };
  }),
};