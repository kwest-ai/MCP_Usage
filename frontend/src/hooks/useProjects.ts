import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { Project } from '@/types';

// Project response types
interface ProjectListResponse {
  projects: Project[];
}

interface ProjectDetailResponse extends Project {
  stats: {
    total_tests: number;
    total_runs: number;
    success_rate: number;
    recent_activity: number;
  };
}

interface CreateProjectRequest {
  name: string;
  description?: string;
}

// Query keys
export const projectKeys = {
  all: ['projects'] as const,
  lists: () => [...projectKeys.all, 'list'] as const,
  details: () => [...projectKeys.all, 'detail'] as const,
  detail: (id: string) => [...projectKeys.details(), id] as const,
};

// Fetch all projects
export const useProjects = () => {
  return useQuery({
    queryKey: projectKeys.lists(),
    queryFn: async () => {
      const response = await apiClient.get<ProjectListResponse>('/projects');
      return response.projects;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes - projects don't change often
  });
};

// Fetch single project with stats
export const useProject = (id: string) => {
  return useQuery({
    queryKey: projectKeys.detail(id),
    queryFn: () => apiClient.get<ProjectDetailResponse>(`/projects/${id}`),
    staleTime: 1 * 60 * 1000, // 1 minute
    enabled: !!id,
  });
};

// Create project mutation
export const useCreateProject = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateProjectRequest) =>
      apiClient.post<Project>('/projects', data),
    onSuccess: () => {
      // Invalidate and refetch projects list
      queryClient.invalidateQueries({ queryKey: projectKeys.lists() });
    },
  });
};