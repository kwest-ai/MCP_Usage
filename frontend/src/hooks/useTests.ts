import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import { Test, CreateTestRequest, UpdateTestRequest, ApiResponse, PaginatedResponse } from '@/types';

// Query keys - using stable references
export const testKeys = {
  all: ['tests'] as const,
  lists: () => [...testKeys.all, 'list'] as const,
  list: (filters: Record<string, any> = {}) => [...testKeys.lists(), filters] as const,
  details: () => [...testKeys.all, 'detail'] as const,
  detail: (id: string) => [...testKeys.details(), id] as const,
};

// Fetch all tests
export const useTests = (filters: Record<string, any> = {}) => {
  return useQuery({
    queryKey: testKeys.list(filters),
    queryFn: () => apiClient.get<PaginatedResponse<Test>>('/api/v1/tests/', { params: filters }),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

// Fetch single test
export const useTest = (id: string) => {
  return useQuery({
    queryKey: testKeys.detail(id),
    queryFn: () => apiClient.get<Test>(`/api/v1/tests/${id}`),
    enabled: !!id,
    staleTime: 5 * 60 * 1000,
  });
};

// Create test mutation
export const useCreateTest = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateTestRequest) => 
      apiClient.post<Test>('/api/v1/tests/', data),
    onSuccess: (newTest) => {
      // Invalidate and refetch tests list
      queryClient.invalidateQueries({ queryKey: testKeys.lists() });
      
      // Set the new test data in cache
      queryClient.setQueryData(testKeys.detail(newTest.id), newTest);
    },
  });
};

// Update test mutation
export const useUpdateTest = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, ...data }: UpdateTestRequest) => 
      apiClient.put<Test>(`/api/v1/tests/${id}`, data),
    onSuccess: (updatedTest) => {
      // Update test in cache
      queryClient.setQueryData(testKeys.detail(updatedTest.id), updatedTest);
      
      // Invalidate tests list to reflect changes
      queryClient.invalidateQueries({ queryKey: testKeys.lists() });
    },
  });
};

// Delete test mutation
export const useDeleteTest = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => 
      apiClient.delete(`/api/v1/tests/${id}`),
    onSuccess: (_, deletedId) => {
      // Remove from cache
      queryClient.removeQueries({ queryKey: testKeys.detail(deletedId) });
      
      // Invalidate lists
      queryClient.invalidateQueries({ queryKey: testKeys.lists() });
    },
  });
};

// Clone test mutation
export const useCloneTest = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => 
      apiClient.post<Test>(`/api/v1/tests/${id}/clone`),
    onSuccess: (clonedTest) => {
      // Invalidate and refetch tests list
      queryClient.invalidateQueries({ queryKey: testKeys.lists() });
      
      // Set the cloned test data in cache
      queryClient.setQueryData(testKeys.detail(clonedTest.id), clonedTest);
    },
  });
};

// Save and run test mutation
export const useSaveAndRunTest = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, plan }: { id: string; plan: Test['plan'] }) => 
      apiClient.post(`/api/v1/tests/${id}/save-and-run`, { plan }),
    onSuccess: (_, variables) => {
      // Invalidate test data to reflect latest changes
      queryClient.invalidateQueries({ queryKey: testKeys.detail(variables.id) });
      
      // Invalidate runs to show the new run
      queryClient.invalidateQueries({ queryKey: ['runs'] });
    },
  });
};

// Utility hooks for common operations
export const useTestOperations = (testId: string) => {
  const updateTest = useUpdateTest();
  const deleteTest = useDeleteTest();
  const cloneTest = useCloneTest();
  const saveAndRun = useSaveAndRunTest();

  const saveTest = (data: Partial<Test>) => {
    return updateTest.mutateAsync({ id: testId, ...data });
  };

  const saveAndRunTest = (plan: Test['plan']) => {
    return saveAndRun.mutateAsync({ id: testId, plan });
  };

  const cloneTestById = () => {
    return cloneTest.mutateAsync(testId);
  };

  const deleteTestById = () => {
    return deleteTest.mutateAsync(testId);
  };

  return {
    saveTest,
    saveAndRunTest,
    cloneTest: cloneTestById,
    deleteTest: deleteTestById,
    isLoading: updateTest.isPending || deleteTest.isPending || cloneTest.isPending || saveAndRun.isPending,
    error: updateTest.error || deleteTest.error || cloneTest.error || saveAndRun.error,
  };
};

// Get test statistics
export const useTestStats = () => {
  return useQuery({
    queryKey: ['tests', 'stats'],
    queryFn: () => apiClient.get('/api/v1/tests/stats'),
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
};