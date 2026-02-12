import { QueryClient, useQuery, useMutation, UseQueryOptions } from '@tanstack/react-query';
import { api, ApiError } from './axios';

// Configure React Query client
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5000, // 5 seconds
      gcTime: 5 * 60 * 1000, // Garbage collect after 5 minutes (was Infinity by default)
    },
    mutations: {
      retry: 0,
    },
  },
});

// ============================================================================
// Types
// ============================================================================

export interface Profile {
  id: string;
  name: string;
  group_name: string | null;
  tags: string[];
  config: Record<string, unknown>;
  engine_type: string;
  user_data_dir: string;
  anti_detection_policy_id: string | null;
  created_at: number;
  updated_at: number;
}

export interface PaginatedProfiles {
  items: Profile[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface HealthResponse {
  status: string;
  version: string;
  uptime_seconds: number;
}

export interface ProfileStats {
  total: number;
  running: number;
  stopped: number;
  groups: number;
}

// ============================================================================
// Health API
// ============================================================================

export const useHealth = () => {
  return useQuery<HealthResponse, ApiError>({
    queryKey: ['health'],
    queryFn: () => api.get('/health').then((res) => res.data),
    refetchInterval: 30000, // Refetch every 30 seconds
  });
};

// ============================================================================
// Profiles API
// ============================================================================

export interface ProfilesQueryParams {
  limit?: number;
  offset?: number;
  group?: string;
  tag?: string;
  status?: 'running' | 'stopped';
}

export const useProfiles = (params: ProfilesQueryParams = {}) => {
  return useQuery<PaginatedProfiles, ApiError>({
    queryKey: ['profiles', params],
    queryFn: () => api.get('/profiles', { params }).then((res) => res.data),
  });
};

export const useProfile = (profileId: string, options?: Omit<UseQueryOptions<Profile, ApiError>, 'queryKey' | 'queryFn'>) => {
  return useQuery<Profile, ApiError>({
    queryKey: ['profile', profileId],
    queryFn: () => api.get(`/profiles/${profileId}`).then((res) => res.data),
    enabled: !!profileId,
    ...options,
  });
};

export const useProfileStats = () => {
  return useQuery<ProfileStats, ApiError>({
    queryKey: ['profileStats'],
    queryFn: async () => {
      // Get all profiles and running profiles to calculate stats
      const [allResponse, runningResponse] = await Promise.all([
        api.get('/profiles', { params: { limit: 1 } }),
        api.get('/profiles', { params: { limit: 1000, status: 'running' } }),
      ]);

      const total = allResponse.data.total;
      const running = runningResponse.data.total;

      // Get unique groups
      const groupsResponse = await api.get('/profiles', { params: { limit: 1000 } });
      const groups = new Set(
        groupsResponse.data.items
          .map((p: Profile) => p.group_name)
          .filter((g: string | null) => g !== null)
      );

      return {
        total,
        running,
        stopped: total - running,
        groups: groups.size,
      };
    },
    staleTime: 10000, // 10 seconds
  });
};

// ============================================================================
// Profile Mutations
// ============================================================================

export interface CreateProfileData {
  name: string;
  group_name?: string | null;
  tags?: string[];
  config?: Record<string, unknown>;
  anti_detection_policy_id?: string | null;
}

export const useCreateProfile = () => {
  return useMutation<Profile, ApiError, CreateProfileData>({
    mutationFn: (data) => api.post('/profiles', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

export const useDeleteProfile = () => {
  return useMutation<void, ApiError, string>({
    mutationFn: (profileId) => api.delete(`/profiles/${profileId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

export interface StartProfileData {
  headless?: boolean;
  open_urls?: string[];
}

export const useStartProfile = () => {
  return useMutation<{ run_id: string; profile_id: string; status: string }, ApiError, { profileId: string; data?: StartProfileData }>({
    mutationFn: ({ profileId, data = {} }) =>
      api.post(`/profiles/${profileId}/start`, data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

export const useStopProfile = () => {
  return useMutation<{ status: string; profile_id: string }, ApiError, string>({
    mutationFn: async (profileId) => {
      try {
        const res = await api.post(`/profiles/${profileId}/stop`);
        return res.data;
      } catch (error: unknown) {
        // If profile is not running, treat as success (already stopped)
        const err = error as ApiError & { response?: { data?: { detail?: { code?: string } } } };
        if (err?.code === 'PROFILE_NOT_RUNNING' || err?.response?.data?.detail?.code === 'PROFILE_NOT_RUNNING') {
          return { status: 'stopped', profile_id: profileId };
        }
        throw error;
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

// ============================================================================
// Update Profile
// ============================================================================

export interface UpdateProfileData {
  name?: string;
  group_name?: string | null;
  tags?: string[];
  config?: Record<string, unknown>;
  anti_detection_policy_id?: string | null;
}

export const useUpdateProfile = () => {
  return useMutation<Profile, ApiError, { profileId: string; data: UpdateProfileData }>({
    mutationFn: ({ profileId, data }) =>
      api.put(`/profiles/${profileId}`, data).then((res) => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profile', profileId] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

// ============================================================================
// Clone Profile
// ============================================================================

export interface CloneProfileData {
  new_name?: string;
  copy_user_data_dir?: boolean;
}

export const useCloneProfile = () => {
  return useMutation<Profile, ApiError, { profileId: string; data?: CloneProfileData }>({
    mutationFn: ({ profileId, data = {} }) =>
      api.post(`/profiles/${profileId}/clone`, data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

// ============================================================================
// Fingerprint Test
// ============================================================================

export interface FingerprintTestResult {
  setting: string;
  category: string;
  saved: unknown;
  actual: unknown;
  match: boolean;
}

export interface FingerprintTestResponse {
  profile_id: string;
  profile_name: string;
  test_url: string;
  test_id?: string;  // ID of stored test record
  total_tests: number;
  passed: number;
  failed: number;
  pass_rate: number;
  results: FingerprintTestResult[];
  script_loaded: boolean;
  navigator_overridden: boolean;
  webgl_poisoned: boolean;
  canvas_protected: boolean;
  audio_protected: boolean;
  media_protected: boolean;
  clientrects_protected: boolean;
  fonts_protected: boolean;
  webrtc_protected: boolean;
  error: string | null;
}

export const useTestFingerprint = () => {
  return useMutation<FingerprintTestResponse, ApiError, { profileId: string; testUrl?: string; timeoutSeconds?: number }>({
    mutationFn: ({ profileId, testUrl, timeoutSeconds }) => {
      const params = new URLSearchParams();
      if (testUrl) params.append('test_url', testUrl);
      if (timeoutSeconds) params.append('timeout_seconds', timeoutSeconds.toString());
      const queryStr = params.toString();
      return api.post(`/profiles/${profileId}/test-fingerprint${queryStr ? `?${queryStr}` : ''}`).then((res) => res.data);
    },
  });
};

// ============================================================================
// Profile Status
// ============================================================================

export interface ProfileStatusResponse {
  profile_id: string;
  run_id: string | null;
  pid: number | null;
  status: string;
  start_ts: number | null;
  end_ts: number | null;
  error_message: string | null;
}

export const useProfileStatus = (profileId: string, options?: { enabled?: boolean; refetchInterval?: number }) => {
  return useQuery<ProfileStatusResponse, ApiError>({
    queryKey: ['profile-status', profileId],
    queryFn: () => api.get(`/profiles/${profileId}/status`).then((res) => res.data),
    enabled: options?.enabled ?? !!profileId,
    refetchInterval: options?.refetchInterval ?? 10000, // Poll every 10 seconds (was 5)
    gcTime: 60000, // Garbage collect after 1 minute
  });
};

// ============================================================================
// Bulk Operations
// ============================================================================

export const useBulkDeleteProfiles = () => {
  return useMutation<void, ApiError, string[]>({
    mutationFn: async (profileIds) => {
      await Promise.all(profileIds.map((id) => api.delete(`/profiles/${id}`)));
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

export const useBulkStartProfiles = () => {
  return useMutation<void, ApiError, string[]>({
    mutationFn: async (profileIds) => {
      await Promise.all(profileIds.map((id) => api.post(`/profiles/${id}/start`, {})));
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

export const useBulkStopProfiles = () => {
  return useMutation<void, ApiError, string[]>({
    mutationFn: async (profileIds) => {
      await Promise.all(profileIds.map((id) => api.post(`/profiles/${id}/stop`)));
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

// ============================================================================
// Concurrency Status
// ============================================================================

export interface ConcurrencyStatus {
  running_count: number;
  soft_limit: number;
  hard_limit: number;
  available_slots: number;
  status: 'normal' | 'warning' | 'critical';
}

export const useConcurrencyStatus = () => {
  return useQuery<ConcurrencyStatus, ApiError>({
    queryKey: ['concurrency-status'],
    queryFn: () => api.get('/profiles/concurrency-status').then((res) => res.data),
    refetchInterval: 10000, // Poll every 10 seconds
  });
};

// ============================================================================
// Tags
// ============================================================================

export const useTags = () => {
  return useQuery<string[], ApiError>({
    queryKey: ['tags'],
    queryFn: async () => {
      // Get all profiles to extract unique tags
      const response = await api.get('/profiles', { params: { limit: 1000 } });
      const allTags = response.data.items.flatMap((p: Profile) => p.tags || []);
      return [...new Set(allTags)] as string[];
    },
    staleTime: 30000, // 30 seconds
  });
};

export const useTagsWithCount = () => {
  return useQuery<{ tag: string; count: number }[], ApiError>({
    queryKey: ['tags-with-count'],
    queryFn: async () => {
      const response = await api.get('/profiles', { params: { limit: 1000 } });
      const tagCounts: Record<string, number> = {};

      response.data.items.forEach((p: Profile) => {
        (p.tags || []).forEach((tag) => {
          tagCounts[tag] = (tagCounts[tag] || 0) + 1;
        });
      });

      return Object.entries(tagCounts)
        .map(([tag, count]) => ({ tag, count }))
        .sort((a, b) => b.count - a.count);
    },
    staleTime: 30000,
  });
};

// ============================================================================
// Anti-Detection Policies
// ============================================================================

export interface AntiDetectionPolicy {
  id: string;
  name: string;
  enabled: boolean;
  seed: string;
  techniques: Record<string, unknown>;
  aggressiveness: string;
  last_test: number | null;
  created_at: number;
}

export interface PaginatedPolicies {
  items: AntiDetectionPolicy[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface AntiDetectionPreset {
  name: string;
  description: string;
  aggressiveness: string;
}

export const useAntiDetectionPolicies = (options?: UseQueryOptions<PaginatedPolicies, ApiError>) => {
  return useQuery<PaginatedPolicies, ApiError>({
    queryKey: ['anti-detection-policies'],
    queryFn: async (): Promise<PaginatedPolicies> => {
      const response = await api.get('/anti-detection/policies');
      return response.data;
    },
    ...options,
  });
};

export const useAntiDetectionPolicy = (policyId: string, options?: UseQueryOptions<AntiDetectionPolicy, ApiError>) => {
  return useQuery<AntiDetectionPolicy, ApiError>({
    queryKey: ['anti-detection-policy', policyId],
    queryFn: async (): Promise<AntiDetectionPolicy> => {
      const response = await api.get(`/anti-detection/policies/${policyId}`);
      return response.data;
    },
    enabled: !!policyId,
    ...options,
  });
};

export const useAntiDetectionPresets = () => {
  return useQuery<AntiDetectionPreset[], ApiError>({
    queryKey: ['anti-detection-presets'],
    queryFn: async (): Promise<AntiDetectionPreset[]> => {
      const response = await api.get('/anti-detection/presets');
      return response.data;
    },
  });
};

export const useCreateAntiDetectionPolicy = () => {
  return useMutation<AntiDetectionPolicy, ApiError, { name: string; preset?: string; enabled?: boolean }>({
    mutationFn: async (data) => {
      const response = await api.post('/anti-detection/policies', data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['anti-detection-policies'] });
    },
  });
};

// ============================================================================
// Groups
// ============================================================================

export const useGroups = () => {
  return useQuery<string[], ApiError>({
    queryKey: ['groups'],
    queryFn: async (): Promise<string[]> => {
      const response = await api.get('/profiles', { params: { limit: 1000 } });
      const groups: string[] = response.data.items
        .map((p: Profile) => p.group_name)
        .filter((g: string | null): g is string => g !== null);
      return [...new Set(groups)] as string[];
    },
    staleTime: 30000,
  });
};

// ============================================================================
// Sync Server API (Cloud Sync)
// ============================================================================

// Sync server base URL - separate from local API
const SYNC_API_BASE = import.meta.env.VITE_SYNC_API_URL || 'http://localhost:8766/api/v1';

// Create a separate axios instance for sync server
import axios from 'axios';

const syncApi = axios.create({
  baseURL: SYNC_API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token interceptor
syncApi.interceptors.request.use((config) => {
  const token = localStorage.getItem('sync_access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Sync Auth Types
export interface SyncUser {
  id: string;
  email: string;
  created_at: string;
}

export interface SyncTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface SyncDevice {
  device_id: string;
  device_name: string;
  device_type: string;
  os_info: string | null;
  last_sync: string | null;
  registered_at: string;
}

export interface SyncStatus {
  last_sync: string | null;
  pending_changes: number;
  total_items: number;
}

// Auth State Management
export const syncAuthState = {
  isAuthenticated: () => !!localStorage.getItem('sync_access_token'),
  getUser: (): SyncUser | null => {
    const userJson = localStorage.getItem('sync_user');
    return userJson ? JSON.parse(userJson) : null;
  },
  setTokens: (tokens: SyncTokens) => {
    localStorage.setItem('sync_access_token', tokens.access_token);
    localStorage.setItem('sync_refresh_token', tokens.refresh_token);
  },
  setUser: (user: SyncUser) => {
    localStorage.setItem('sync_user', JSON.stringify(user));
  },
  clear: () => {
    localStorage.removeItem('sync_access_token');
    localStorage.removeItem('sync_refresh_token');
    localStorage.removeItem('sync_user');
    localStorage.removeItem('sync_device_id');
  },
  getDeviceId: () => localStorage.getItem('sync_device_id'),
  setDeviceId: (id: string) => localStorage.setItem('sync_device_id', id),
};

// Sync Auth Hooks
export const useSyncRegister = () => {
  return useMutation<SyncUser, ApiError, { email: string; password: string }>({
    mutationFn: async ({ email, password }) => {
      const response = await syncApi.post('/auth/register', { email, password });
      return response.data;
    },
  });
};

export const useSyncLogin = () => {
  return useMutation<SyncTokens, ApiError, { email: string; password: string }>({
    mutationFn: async ({ email, password }) => {
      const formData = new URLSearchParams();
      formData.append('username', email);
      formData.append('password', password);
      const response = await syncApi.post('/auth/login', formData, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      });
      syncAuthState.setTokens(response.data);
      // Fetch user info
      const userResponse = await syncApi.get('/auth/me');
      syncAuthState.setUser(userResponse.data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sync-user'] });
      queryClient.invalidateQueries({ queryKey: ['sync-devices'] });
    },
  });
};

export const useSyncLogout = () => {
  return useMutation<void, ApiError, void>({
    mutationFn: async () => {
      syncAuthState.clear();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sync-user'] });
      queryClient.invalidateQueries({ queryKey: ['sync-devices'] });
      queryClient.invalidateQueries({ queryKey: ['sync-status'] });
    },
  });
};

export const useSyncUser = () => {
  return useQuery<SyncUser | null, ApiError>({
    queryKey: ['sync-user'],
    queryFn: async () => {
      if (!syncAuthState.isAuthenticated()) {
        return null;
      }
      try {
        const response = await syncApi.get('/auth/me');
        syncAuthState.setUser(response.data);
        return response.data;
      } catch {
        syncAuthState.clear();
        return null;
      }
    },
    staleTime: 60000,
  });
};

// Device Management Hooks
export const useSyncDevices = () => {
  return useQuery<SyncDevice[], ApiError>({
    queryKey: ['sync-devices'],
    queryFn: async () => {
      if (!syncAuthState.isAuthenticated()) {
        return [];
      }
      const response = await syncApi.get('/devices/list');
      return response.data.devices;
    },
    enabled: syncAuthState.isAuthenticated(),
  });
};

export const useRegisterDevice = () => {
  return useMutation<SyncDevice, ApiError, { device_name: string; device_type?: string; os_info?: string }>({
    mutationFn: async (data) => {
      const response = await syncApi.post('/devices/register', data);
      syncAuthState.setDeviceId(response.data.device_id);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sync-devices'] });
    },
  });
};

export const useRevokeDevice = () => {
  return useMutation<void, ApiError, string>({
    mutationFn: async (deviceId) => {
      await syncApi.delete(`/devices/${deviceId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sync-devices'] });
    },
  });
};

// Sync Operations Hooks
export const useSyncStatus = (deviceId: string | null) => {
  return useQuery<SyncStatus, ApiError>({
    queryKey: ['sync-status', deviceId],
    queryFn: async () => {
      if (!deviceId) {
        return { last_sync: null, pending_changes: 0, total_items: 0 };
      }
      const response = await syncApi.get('/sync/status', { params: { device_id: deviceId } });
      return response.data;
    },
    enabled: syncAuthState.isAuthenticated() && !!deviceId,
    refetchInterval: 30000,
  });
};

export const useSyncPush = () => {
  return useMutation<{ accepted: number; rejected: number; conflicts: unknown[] }, ApiError, void>({
    mutationFn: async () => {
      const deviceId = syncAuthState.getDeviceId();
      if (!deviceId) {
        throw new Error('No device registered');
      }
      // Get local profiles to push
      const profilesResponse = await api.get('/profiles', { params: { limit: 1000 } });
      const items = profilesResponse.data.items.map((p: Profile) => ({
        item_id: p.id,
        item_type: 'profile',
        data: p,
        updated_at: new Date(p.updated_at * 1000).toISOString(),
        deleted: false,
      }));
      const response = await syncApi.post('/sync/push', {
        device_id: deviceId,
        items,
      });
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sync-status'] });
    },
  });
};

export const useSyncPull = () => {
  return useMutation<{ items: unknown[]; total: number }, ApiError, void>({
    mutationFn: async () => {
      const deviceId = syncAuthState.getDeviceId();
      if (!deviceId) {
        throw new Error('No device registered');
      }
      const response = await syncApi.post('/sync/pull', {
        device_id: deviceId,
      });
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sync-status'] });
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
    },
  });
};

// ============================================================================
// Sessions API
// ============================================================================

export interface ExportSessionResponse {
  export_path: string;
  profile_id: string;
  include_user_data_dir: boolean;
}

export interface ImportSessionResponse {
  imported_profile_id: string;
  cookies_count: number;
  local_storage_count: number;
}

export interface RestoreSessionResponse {
  profile_id: string;
  restored: boolean;
  message: string;
}

export const useExportSession = () => {
  return useMutation<ExportSessionResponse, ApiError, { profile_id: string; include_user_data_dir?: boolean }>({
    mutationFn: (data) => {
      const formData = new FormData();
      formData.append('profile_id', data.profile_id);
      formData.append('include_local_storage', 'true');
      formData.append('include_session_storage', 'true');
      return api.post('/sessions/export', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }).then((res) => res.data);
    },
  });
};

export const useImportSession = () => {
  return useMutation<ImportSessionResponse, ApiError, FormData>({
    mutationFn: (formData) =>
      api.post('/sessions/import', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
    },
  });
};

export const useRestoreSession = () => {
  return useMutation<RestoreSessionResponse, ApiError, { profile_id: string; export_path: string }>({
    mutationFn: (data) => api.post('/sessions/restore', data).then((res) => res.data),
  });
};

// ============================================================================
// Profile Cookies API
// ============================================================================

export interface Cookie {
  name: string;
  value: string;
  domain: string;
  path: string;
  expires: number;
  secure: boolean;
  httpOnly: boolean;
  sameSite?: string;
}

export interface CookieImportResponse {
  imported: number;
  skipped: number;
  errors: string[];
}

export interface CookieExportResponse {
  export_path: string;
  format: string;
  count: number;
}

export const useProfileCookies = (profileId: string, options?: { enabled?: boolean }) => {
  return useQuery<Cookie[], ApiError>({
    queryKey: ['profile-cookies', profileId],
    queryFn: () => api.get(`/profiles/${profileId}/cookies`).then((res) => res.data),
    enabled: options?.enabled ?? !!profileId,
  });
};

export const useImportCookies = () => {
  return useMutation<CookieImportResponse, ApiError, { profileId: string; formData: FormData }>({
    mutationFn: ({ profileId, formData }) =>
      api.post(`/profiles/${profileId}/cookies/import`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }).then((res) => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-cookies', profileId] });
    },
  });
};

export const useExportCookies = () => {
  return useMutation<CookieExportResponse, ApiError, { profileId: string; format?: 'playwright' | 'netscape' | 'json' }>({
    mutationFn: ({ profileId, format = 'json' }) => {
      const formData = new FormData();
      formData.append('format', format);
      return api.post(`/profiles/${profileId}/cookies/export`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }).then((res) => res.data);
    },
  });
};

// ============================================================================
// Bookmarks API
// ============================================================================

export interface Bookmark {
  id: string;
  profile_id: string;
  title: string;
  url: string;
  folder: string | null;
  position: number;
  created_at: number;
  updated_at: number;
}

export interface PaginatedBookmarks {
  items: Bookmark[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface BookmarkFolder {
  name: string;
  count: number;
}

export interface BulkBookmarkResponse {
  created: number;
  errors: string[];
}

export const useProfileBookmarks = (
  profileId: string,
  params?: { folder?: string; limit?: number; offset?: number },
  options?: { enabled?: boolean }
) => {
  return useQuery<PaginatedBookmarks, ApiError>({
    queryKey: ['profile-bookmarks', profileId, params],
    queryFn: () => api.get(`/profiles/${profileId}/bookmarks`, { params }).then((res) => res.data),
    enabled: options?.enabled ?? !!profileId,
  });
};

export const useBookmarkFolders = (profileId: string, options?: { enabled?: boolean }) => {
  return useQuery<BookmarkFolder[], ApiError>({
    queryKey: ['bookmark-folders', profileId],
    queryFn: () => api.get(`/profiles/${profileId}/bookmarks/folders`).then((res) => res.data),
    enabled: options?.enabled ?? !!profileId,
  });
};

export const useBookmark = (profileId: string, bookmarkId: string) => {
  return useQuery<Bookmark, ApiError>({
    queryKey: ['bookmark', profileId, bookmarkId],
    queryFn: () => api.get(`/profiles/${profileId}/bookmarks/${bookmarkId}`).then((res) => res.data),
    enabled: !!profileId && !!bookmarkId,
  });
};

export const useCreateBookmark = () => {
  return useMutation<Bookmark, ApiError, { profileId: string; data: Partial<Bookmark> }>({
    mutationFn: ({ profileId, data }) =>
      api.post(`/profiles/${profileId}/bookmarks`, data).then((res) => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
      queryClient.invalidateQueries({ queryKey: ['bookmark-folders', profileId] });
    },
  });
};

export const useUpdateBookmark = () => {
  return useMutation<Bookmark, ApiError, { profileId: string; bookmarkId: string; data: Partial<Bookmark> }>({
    mutationFn: ({ profileId, bookmarkId, data }) =>
      api.put(`/profiles/${profileId}/bookmarks/${bookmarkId}`, data).then((res) => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
    },
  });
};

export const useDeleteBookmark = () => {
  return useMutation<void, ApiError, { profileId: string; bookmarkId: string }>({
    mutationFn: ({ profileId, bookmarkId }) =>
      api.delete(`/profiles/${profileId}/bookmarks/${bookmarkId}`),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
      queryClient.invalidateQueries({ queryKey: ['bookmark-folders', profileId] });
    },
  });
};

export const useBulkCreateBookmarks = () => {
  return useMutation<BulkBookmarkResponse, ApiError, { profileId: string; bookmarks: Partial<Bookmark>[] }>({
    mutationFn: ({ profileId, bookmarks }) =>
      api.post(`/profiles/${profileId}/bookmarks/bulk`, { bookmarks }).then((res) => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
      queryClient.invalidateQueries({ queryKey: ['bookmark-folders', profileId] });
    },
  });
};

export const useDeleteAllBookmarks = () => {
  return useMutation<{ deleted: number }, ApiError, { profileId: string; folder?: string }>({
    mutationFn: ({ profileId, folder }) =>
      api.delete(`/profiles/${profileId}/bookmarks`, { params: { folder } }).then((res) => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
      queryClient.invalidateQueries({ queryKey: ['bookmark-folders', profileId] });
    },
  });
};

// ============================================================================
// Extension Packs API
// ============================================================================

export interface Extension {
  id: string;
  name: string;
  path: string;
  enabled: boolean;
}

export interface ExtensionPack {
  id: string;
  name: string;
  description: string | null;
  extensions: Extension[];
  created_at: number;
  updated_at: number;
}

export interface PaginatedExtensionPacks {
  items: ExtensionPack[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export const useExtensionPacks = (params?: { limit?: number; offset?: number; enabled?: boolean }) => {
  const { enabled = true, ...queryParams } = params || {};
  return useQuery<PaginatedExtensionPacks, ApiError>({
    queryKey: ['extension-packs', queryParams],
    queryFn: () => api.get('/extension-packs', { params: queryParams }).then((res) => res.data),
    enabled,
  });
};

export const useExtensionPack = (packId: string) => {
  return useQuery<ExtensionPack, ApiError>({
    queryKey: ['extension-pack', packId],
    queryFn: () => api.get(`/extension-packs/${packId}`).then((res) => res.data),
    enabled: !!packId,
  });
};

export const useCreateExtensionPack = () => {
  return useMutation<ExtensionPack, ApiError, { name: string; description?: string; extensions?: Partial<Extension>[] }>({
    mutationFn: (data) => api.post('/extension-packs', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['extension-packs'] });
    },
  });
};

export const useUpdateExtensionPack = () => {
  return useMutation<ExtensionPack, ApiError, { packId: string; data: Partial<ExtensionPack> }>({
    mutationFn: ({ packId, data }) =>
      api.put(`/extension-packs/${packId}`, data).then((res) => res.data),
    onSuccess: (_, { packId }) => {
      queryClient.invalidateQueries({ queryKey: ['extension-packs'] });
      queryClient.invalidateQueries({ queryKey: ['extension-pack', packId] });
    },
  });
};

export const useDeleteExtensionPack = () => {
  return useMutation<void, ApiError, string>({
    mutationFn: (packId) => api.delete(`/extension-packs/${packId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['extension-packs'] });
    },
  });
};

// Profile Extension Pack Association
export const useProfileExtensionPacks = (profileId: string, options?: { enabled?: boolean }) => {
  return useQuery<ExtensionPack[], ApiError>({
    queryKey: ['profile-extension-packs', profileId],
    queryFn: () => api.get(`/profiles/${profileId}/extension-packs`).then((res) => res.data),
    enabled: options?.enabled ?? !!profileId,
  });
};

export const useAttachExtensionPack = () => {
  return useMutation<void, ApiError, { profileId: string; packId: string }>({
    mutationFn: ({ profileId, packId }) =>
      api.post(`/profiles/${profileId}/extension-packs/${packId}`),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-extension-packs', profileId] });
    },
  });
};

export const useDetachExtensionPack = () => {
  return useMutation<void, ApiError, { profileId: string; packId: string }>({
    mutationFn: ({ profileId, packId }) =>
      api.delete(`/profiles/${profileId}/extension-packs/${packId}`),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-extension-packs', profileId] });
    },
  });
};

// ============================================================================
// Anti-Detection Policies (Complete CRUD)
// ============================================================================

export interface AntiDetectTestReport {
  profile_id: string | null;
  run_id: string;
  ts: number;
  report: Record<string, unknown>;
}

export interface ValidateResponse {
  valid: boolean;
  errors: string[];
  warnings: string[];
}

export const useUpdateAntiDetectionPolicy = () => {
  return useMutation<AntiDetectionPolicy, ApiError, { policyId: string; data: Partial<AntiDetectionPolicy> }>({
    mutationFn: ({ policyId, data }) =>
      api.put(`/anti-detection/policies/${policyId}`, data).then((res) => res.data),
    onSuccess: (_, { policyId }) => {
      queryClient.invalidateQueries({ queryKey: ['anti-detection-policies'] });
      queryClient.invalidateQueries({ queryKey: ['anti-detection-policy', policyId] });
    },
  });
};

export const useDeleteAntiDetectionPolicy = () => {
  return useMutation<void, ApiError, string>({
    mutationFn: (policyId) => api.delete(`/anti-detection/policies/${policyId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['anti-detection-policies'] });
    },
  });
};

export const useTestAntiDetection = () => {
  return useMutation<AntiDetectTestReport, ApiError, { profile_id?: string; overrides?: Record<string, unknown> }>({
    mutationFn: (data) => api.post('/anti-detection/test', data).then((res) => res.data),
  });
};

export const useValidateAntiDetection = () => {
  return useMutation<ValidateResponse, ApiError, { config: Record<string, unknown> }>({
    mutationFn: (data) => api.post('/anti-detection/validate', data).then((res) => res.data),
  });
};

export const useAntiDetectionPresetConfig = (presetName: string) => {
  return useQuery<Record<string, unknown>, ApiError>({
    queryKey: ['anti-detection-preset-config', presetName],
    queryFn: () => api.get(`/anti-detection/presets/${presetName}`).then((res) => res.data),
    enabled: !!presetName,
  });
};

export const useGenerateAntiDetectScript = () => {
  return useMutation<{ script: string }, ApiError, { policy_id?: string; techniques?: Record<string, unknown> }>({
    mutationFn: (data) => api.post('/anti-detection/generate-script', data).then((res) => res.data),
  });
};

// ============================================================================
// DNS Resolvers API
// ============================================================================

export interface DNSResolver {
  id: string;
  name: string;
  resolver_type: string;
  servers: string[];
  doh_url: string | null;
  enabled: boolean;
  created_at: number;
  updated_at: number;
}

export interface PaginatedDNSResolvers {
  items: DNSResolver[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface DNSResolverPreset {
  name: string;
  description: string;
  resolver_type: string;
  servers: string[];
  doh_url: string | null;
}

export interface DNSTestResponse {
  success: boolean;
  latency_ms: number;
  resolved_ip: string | null;
  error: string | null;
}

export const useDNSResolvers = (params?: { limit?: number; offset?: number; enabled?: boolean }) => {
  const { enabled = true, ...queryParams } = params || {};
  return useQuery<PaginatedDNSResolvers, ApiError>({
    queryKey: ['dns-resolvers', queryParams],
    queryFn: () => api.get('/dns-resolvers', { params: queryParams }).then((res) => res.data),
    enabled,
  });
};

export const useDNSResolver = (resolverId: string) => {
  return useQuery<DNSResolver, ApiError>({
    queryKey: ['dns-resolver', resolverId],
    queryFn: () => api.get(`/dns-resolvers/${resolverId}`).then((res) => res.data),
    enabled: !!resolverId,
  });
};

export const useDNSResolverPresets = () => {
  return useQuery<DNSResolverPreset[], ApiError>({
    queryKey: ['dns-resolver-presets'],
    queryFn: () => api.get('/dns-resolvers/presets').then((res) => res.data),
  });
};

export const useCreateDNSResolver = () => {
  return useMutation<DNSResolver, ApiError, Partial<DNSResolver>>({
    mutationFn: (data) => api.post('/dns-resolvers', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dns-resolvers'] });
    },
  });
};

export const useCreateDNSResolverFromPreset = () => {
  return useMutation<DNSResolver, ApiError, { preset: string; name: string }>({
    mutationFn: (data) => api.post('/dns-resolvers/from-preset', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dns-resolvers'] });
    },
  });
};

export const useUpdateDNSResolver = () => {
  return useMutation<DNSResolver, ApiError, { resolverId: string; data: Partial<DNSResolver> }>({
    mutationFn: ({ resolverId, data }) =>
      api.put(`/dns-resolvers/${resolverId}`, data).then((res) => res.data),
    onSuccess: (_, { resolverId }) => {
      queryClient.invalidateQueries({ queryKey: ['dns-resolvers'] });
      queryClient.invalidateQueries({ queryKey: ['dns-resolver', resolverId] });
    },
  });
};

export const useDeleteDNSResolver = () => {
  return useMutation<void, ApiError, string>({
    mutationFn: (resolverId) => api.delete(`/dns-resolvers/${resolverId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dns-resolvers'] });
    },
  });
};

export const useTestDNSResolver = () => {
  return useMutation<DNSTestResponse, ApiError, { resolverId: string; domain?: string }>({
    mutationFn: ({ resolverId, domain = 'google.com' }) =>
      api.post(`/dns-resolvers/${resolverId}/test`, { domain }).then((res) => res.data),
  });
};

// ============================================================================
// TLS Profiles API
// ============================================================================

export interface TLSProfile {
  id: string;
  name: string;
  ja3_string: string | null;
  cipher_suites: string[];
  extensions: string[];
  curves: string[];
  created_at: number;
  updated_at: number;
}

export interface PaginatedTLSProfiles {
  items: TLSProfile[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface TLSTestResponse {
  success: boolean;
  ja3_fingerprint: string | null;
  error: string | null;
}

export const useTLSProfiles = (params?: { limit?: number; offset?: number; enabled?: boolean }) => {
  const { enabled = true, ...queryParams } = params || {};
  return useQuery<PaginatedTLSProfiles, ApiError>({
    queryKey: ['tls-profiles', queryParams],
    queryFn: () => api.get('/tls-profiles', { params: queryParams }).then((res) => res.data),
    enabled,
  });
};

export const useTLSProfile = (profileId: string) => {
  return useQuery<TLSProfile, ApiError>({
    queryKey: ['tls-profile', profileId],
    queryFn: () => api.get(`/tls-profiles/${profileId}`).then((res) => res.data),
    enabled: !!profileId,
  });
};

export const useCreateTLSProfile = () => {
  return useMutation<TLSProfile, ApiError, Partial<TLSProfile>>({
    mutationFn: (data) => api.post('/tls-profiles', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tls-profiles'] });
    },
  });
};

export const useUpdateTLSProfile = () => {
  return useMutation<TLSProfile, ApiError, { profileId: string; data: Partial<TLSProfile> }>({
    mutationFn: ({ profileId, data }) =>
      api.put(`/tls-profiles/${profileId}`, data).then((res) => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['tls-profiles'] });
      queryClient.invalidateQueries({ queryKey: ['tls-profile', profileId] });
    },
  });
};

export const useDeleteTLSProfile = () => {
  return useMutation<void, ApiError, string>({
    mutationFn: (profileId) => api.delete(`/tls-profiles/${profileId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tls-profiles'] });
    },
  });
};

export const useTestTLSProfile = () => {
  return useMutation<TLSTestResponse, ApiError, string>({
    mutationFn: (profileId) => api.post(`/tls-profiles/${profileId}/test`).then((res) => res.data),
  });
};

// ============================================================================
// Native Shim API
// ============================================================================

export interface NativeShimStatus {
  running: boolean;
  version: string | null;
  port_range: { start: number; end: number };
  active_endpoints: number;
  uptime_seconds: number | null;
}

export interface NativeShimEndpoint {
  profile_id: string;
  port: number;
  tls_profile_id: string | null;
  dns_resolver_id: string | null;
  created_at: number;
}

export interface PaginatedNativeShimEndpoints {
  items: NativeShimEndpoint[];
  total: number;
}

export const useNativeShimStatus = () => {
  return useQuery<NativeShimStatus, ApiError>({
    queryKey: ['native-shim-status'],
    queryFn: () => api.get('/native-shim/status').then((res) => res.data),
    refetchInterval: 10000,
  });
};

export const useStartNativeShim = () => {
  return useMutation<{ status: string; message: string }, ApiError, void>({
    mutationFn: () => api.post('/native-shim/start').then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['native-shim-status'] });
    },
  });
};

export const useStopNativeShim = () => {
  return useMutation<{ status: string; message: string }, ApiError, void>({
    mutationFn: () => api.post('/native-shim/stop').then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['native-shim-status'] });
      queryClient.invalidateQueries({ queryKey: ['native-shim-endpoints'] });
    },
  });
};

export const useNativeShimEndpoints = () => {
  return useQuery<PaginatedNativeShimEndpoints, ApiError>({
    queryKey: ['native-shim-endpoints'],
    queryFn: () => api.get('/native-shim/endpoints').then((res) => res.data),
  });
};

export const useCreateNativeShimEndpoint = () => {
  return useMutation<NativeShimEndpoint, ApiError, { profile_id: string; tls_profile_id?: string; dns_resolver_id?: string }>({
    mutationFn: (data) => api.post('/native-shim/endpoints', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['native-shim-endpoints'] });
      queryClient.invalidateQueries({ queryKey: ['native-shim-status'] });
    },
  });
};

export const useNativeShimEndpoint = (profileId: string) => {
  return useQuery<NativeShimEndpoint, ApiError>({
    queryKey: ['native-shim-endpoint', profileId],
    queryFn: () => api.get(`/native-shim/endpoints/${profileId}`).then((res) => res.data),
    enabled: !!profileId,
  });
};

export const useDeleteNativeShimEndpoint = () => {
  return useMutation<void, ApiError, string>({
    mutationFn: (profileId) => api.delete(`/native-shim/endpoints/${profileId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['native-shim-endpoints'] });
      queryClient.invalidateQueries({ queryKey: ['native-shim-status'] });
    },
  });
};

// ============================================================================
// OS Helper API
// ============================================================================

export interface OSHelperStatus {
  available: boolean;
  version: string | null;
  admin_rights: boolean;
  os_info: string | null;
}

export interface NetworkAdapter {
  name: string;
  mac_address: string;
  description: string;
  status: string;
  ip_address: string | null;
}

export interface OSHelperAction {
  id: string;
  action_type: string;
  profile_id: string | null;
  original_value: string;
  new_value: string;
  status: string;
  error_message: string | null;
  created_at: number;
  rolled_back_at: number | null;
}

export interface PaginatedOSHelperActions {
  items: OSHelperAction[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface RollbackResponse {
  success: boolean;
  message: string;
  rolled_back_actions: number;
}

export const useOSHelperStatus = () => {
  return useQuery<OSHelperStatus, ApiError>({
    queryKey: ['os-helper-status'],
    queryFn: () => api.get('/os-helper/status').then((res) => res.data),
    refetchInterval: 30000,
  });
};

export const useNetworkAdapters = () => {
  return useQuery<{ adapters: NetworkAdapter[] }, ApiError>({
    queryKey: ['network-adapters'],
    queryFn: () => api.get('/os-helper/adapters').then((res) => res.data),
  });
};

export const useChangeMACAddress = () => {
  return useMutation<OSHelperAction, ApiError, { adapter_name: string; new_mac?: string; profile_id?: string }>({
    mutationFn: (data) => api.post('/os-helper/mac-change', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
      queryClient.invalidateQueries({ queryKey: ['network-adapters'] });
    },
  });
};

export const useChangeDeviceName = () => {
  return useMutation<OSHelperAction, ApiError, { new_name: string; profile_id?: string }>({
    mutationFn: (data) => api.post('/os-helper/device-name', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
    },
  });
};

export const useManageFirewallRule = () => {
  return useMutation<OSHelperAction, ApiError, { action: 'add' | 'remove'; rule_name: string; program_path?: string; profile_id?: string }>({
    mutationFn: (data) => api.post('/os-helper/firewall-rules', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
    },
  });
};

export const useOSHelperActions = (params?: { profile_id?: string; action_type?: string; limit?: number; offset?: number }) => {
  return useQuery<PaginatedOSHelperActions, ApiError>({
    queryKey: ['os-helper-actions', params],
    queryFn: () => api.get('/os-helper/actions', { params }).then((res) => res.data),
  });
};

export const useRollbackAction = () => {
  return useMutation<RollbackResponse, ApiError, string>({
    mutationFn: (actionId) => api.post(`/os-helper/actions/${actionId}/rollback`).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
      queryClient.invalidateQueries({ queryKey: ['network-adapters'] });
    },
  });
};

export const useRollbackProfileActions = () => {
  return useMutation<RollbackResponse, ApiError, string>({
    mutationFn: (profileId) => api.post(`/os-helper/profiles/${profileId}/rollback`).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
      queryClient.invalidateQueries({ queryKey: ['network-adapters'] });
    },
  });
};

// ============================================================================
// Logs & Audit API
// ============================================================================

export interface LogEntry {
  ts: number;
  level: string;
  service: string;
  event: string;
  run_id: string | null;
  profile_id: string | null;
  msg: string;
  meta: Record<string, unknown>;
}

export interface LogsResponse {
  logs: LogEntry[];
  total: number;
  has_more: boolean;
  parsed_lines?: number;
  invalid_lines?: number;
}

export interface AuditEvent {
  id: string;
  ts: number;
  event_type: string;
  actor: string;
  profile_id: string | null;
  details: Record<string, unknown> | null;
}

export interface AuditResponse {
  events: AuditEvent[];
  total: number;
  has_more: boolean;
}

export const useLogs = (params?: {
  level?: string;
  from_ts?: number;
  to_ts?: number;
  service?: string;
  profile_id?: string;
  run_id?: string;
  text_search?: string;
  limit?: number;
  offset?: number;
}) => {
  return useQuery<LogsResponse, ApiError>({
    queryKey: ['logs', params],
    queryFn: () => api.get('/logs', { params }).then((res) => res.data),
  });
};

export const useAuditEvents = (params?: {
  profile_id?: string;
  event_type?: string;
  actor?: string;
  from_ts?: number;
  to_ts?: number;
  limit?: number;
  offset?: number;
}) => {
  return useQuery<AuditResponse, ApiError>({
    queryKey: ['audit-events', params],
    queryFn: () => api.get('/audit', { params }).then((res) => res.data),
  });
};

// ============================================================================
// Run Instances (Browser Sessions)
// ============================================================================

export interface RunInstance {
  id: string;
  profile_id: string | null;
  pid: number | null;
  status: 'STARTING' | 'RUNNING' | 'STOPPED' | 'FAILED';
  start_ts: number | null;
  end_ts: number | null;
  log_path: string | null;
  error_message: string | null;
}

export interface RunInstancesResponse {
  instances: RunInstance[];
  total: number;
  has_more: boolean;
}

export interface CleanupResponse {
  cleaned_count: number;
  message: string;
}

export const useRunInstances = (params?: {
  profile_id?: string;
  status?: string;
  limit?: number;
  offset?: number;
}) => {
  return useQuery<RunInstancesResponse, ApiError>({
    queryKey: ['run-instances', params],
    queryFn: () => api.get('/runs', { params }).then((res) => res.data),
  });
};

export const useCleanupStaleRuns = () => {
  return useMutation<CleanupResponse, ApiError, { stale_threshold_hours?: number }>({
    mutationFn: (params) =>
      api.post('/runs/cleanup', null, { params }).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['run-instances'] });
    },
  });
};

// ============================================================================
// Bulk Profile Operations
// ============================================================================

export interface BulkCreateResult {
  created: number;
  failed: number;
  errors: { index: number; error: string }[];
  profiles: Profile[];
}

export const useBulkCreateProfiles = () => {
  return useMutation<BulkCreateResult, ApiError, { profiles: Partial<Profile>[] }>({
    mutationFn: (data) => api.post('/profiles/bulk', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

export const useBulkCreateProfilesFromCSV = () => {
  return useMutation<BulkCreateResult, ApiError, FormData>({
    mutationFn: (formData) =>
      api.post('/profiles/bulk/csv', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

// ============================================================================
// Health (Detailed)
// ============================================================================

export interface ComponentHealth {
  name: string;
  status: 'healthy' | 'degraded' | 'unhealthy';
  details: Record<string, unknown>;
}

export interface DetailedHealthResponse {
  status: string;
  version: string;
  timestamp: number;
  uptime_seconds: number;
  components: ComponentHealth[];
}

export const useDetailedHealth = () => {
  return useQuery<DetailedHealthResponse, ApiError>({
    queryKey: ['health-detailed'],
    queryFn: () => api.get('/health/detailed').then((res) => res.data),
    refetchInterval: 60000,
  });
};

// ============================================================================
// Proxies API (For future backend implementation)
// ============================================================================

export interface Proxy {
  id: string;
  name: string;
  type: 'http' | 'https' | 'socks4' | 'socks5';
  host: string;
  port: number;
  username: string | null;
  password: string | null;
  group_name: string | null;
  tags: string[];
  last_tested: number | null;
  last_test_result: string | null;
  created_at: number;
  updated_at: number;
}

export interface PaginatedProxies {
  items: Proxy[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface ProxyTestResponse {
  success: boolean;
  latency_ms: number;
  ip_address: string | null;
  error: string | null;
}

// Note: These hooks are prepared for when the backend proxy API is implemented
export const useProxies = (params?: { limit?: number; offset?: number; group?: string }) => {
  return useQuery<PaginatedProxies, ApiError>({
    queryKey: ['proxies', params],
    queryFn: () => api.get('/proxies', { params }).then((res) => res.data),
  });
};

export const useProxy = (proxyId: string) => {
  return useQuery<Proxy, ApiError>({
    queryKey: ['proxy', proxyId],
    queryFn: () => api.get(`/proxies/${proxyId}`).then((res) => res.data),
    enabled: !!proxyId,
  });
};

export const useCreateProxy = () => {
  return useMutation<Proxy, ApiError, Partial<Proxy>>({
    mutationFn: (data) => api.post('/proxies', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['proxies'] });
    },
  });
};

export const useUpdateProxy = () => {
  return useMutation<Proxy, ApiError, { proxyId: string; data: Partial<Proxy> }>({
    mutationFn: ({ proxyId, data }) =>
      api.put(`/proxies/${proxyId}`, data).then((res) => res.data),
    onSuccess: (_, { proxyId }) => {
      queryClient.invalidateQueries({ queryKey: ['proxies'] });
      queryClient.invalidateQueries({ queryKey: ['proxy', proxyId] });
    },
  });
};

export const useDeleteProxy = () => {
  return useMutation<void, ApiError, string>({
    mutationFn: (proxyId) => api.delete(`/proxies/${proxyId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['proxies'] });
    },
  });
};

export const useTestProxy = () => {
  return useMutation<ProxyTestResponse, ApiError, string>({
    mutationFn: (proxyId) => api.post(`/proxies/${proxyId}/test`).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['proxies'] });
    },
  });
};

// ============================================================================
// Browser Logs API (F12 DevTools Logs)
// ============================================================================

export interface BrowserLogEntry {
  id: number;
  run_id: string;
  profile_id: string | null;
  ts: number;
  log_type: 'console' | 'request' | 'response' | 'error' | 'navigation' | 'network';
  level: string | null;
  message: string | null;
  url: string | null;
  method: string | null;
  status_code: number | null;
  resource_type: string | null;
  duration_ms: number | null;
  size_bytes: number | null;
  details: Record<string, unknown> | null;
}

export interface BrowserLogsResponse {
  logs: BrowserLogEntry[];
  total: number;
  has_more: boolean;
}

export interface NetworkSummary {
  total_requests: number;
  completed: number;
  failed: number;
  total_bytes: number;
  avg_duration_ms: number;
  error_responses: number;
}

export interface ConsoleSummary {
  log: number;
  info: number;
  warn: number;
  error: number;
  debug: number;
}

export interface BrowserLogsSummary {
  run_id: string;
  network: NetworkSummary;
  console: ConsoleSummary;
}

export const useBrowserLogsByRun = (
  runId: string,
  params?: {
    log_type?: string;
    level?: string;
    limit?: number;
    offset?: number;
  },
  options?: { enabled?: boolean }
) => {
  return useQuery<BrowserLogsResponse, ApiError>({
    queryKey: ['browser-logs', 'run', runId, params],
    queryFn: () => api.get(`/browser-logs/run/${runId}`, { params }).then((res) => res.data),
    enabled: options?.enabled ?? !!runId,
  });
};

export const useBrowserLogsByProfile = (
  profileId: string,
  params?: {
    log_type?: string;
    level?: string;
    limit?: number;
    offset?: number;
  },
  options?: { enabled?: boolean }
) => {
  return useQuery<BrowserLogsResponse, ApiError>({
    queryKey: ['browser-logs', 'profile', profileId, params],
    queryFn: () => api.get(`/browser-logs/profile/${profileId}`, { params }).then((res) => res.data),
    enabled: options?.enabled ?? !!profileId,
  });
};

export const useBrowserLogsSummary = (runId: string, options?: { enabled?: boolean }) => {
  return useQuery<BrowserLogsSummary, ApiError>({
    queryKey: ['browser-logs-summary', runId],
    queryFn: () => api.get(`/browser-logs/run/${runId}/summary`).then((res) => res.data),
    enabled: options?.enabled ?? !!runId,
  });
};

export const useDeleteBrowserLogs = () => {
  return useMutation<{ deleted_count: number; message: string }, ApiError, string>({
    mutationFn: (runId) => api.delete(`/browser-logs/run/${runId}`).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['browser-logs'] });
    },
  });
};

export const useCleanupBrowserLogs = () => {
  return useMutation<{ deleted_count: number; message: string }, ApiError, { retention_days?: number }>({
    mutationFn: (params) =>
      api.post('/browser-logs/cleanup', null, { params }).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['browser-logs'] });
    },
  });
};

// ============================================================================
// GUI Logs API (Frontend Browser Logs)
// ============================================================================

export interface GUILogEntry {
  id: number;
  ts: number;
  level: 'error' | 'warn' | 'info' | 'debug';
  source: 'console' | 'error' | 'unhandledrejection' | 'network' | 'csp';
  message: string;
  stack_trace: string | null;
  url: string | null;
  line_number: number | null;
  column_number: number | null;
  user_agent: string | null;
  details: Record<string, unknown> | null;
}

export interface GUILogsResponse {
  logs: GUILogEntry[];
  total: number;
  has_more: boolean;
}

export interface GUILogsSummary {
  total: number;
  recent_hour: number;
  by_level: Record<string, number>;
  by_source: Record<string, number>;
}

export const useGUILogs = (params?: {
  level?: string;
  source?: string;
  from_ts?: number;
  to_ts?: number;
  text_search?: string;
  limit?: number;
  offset?: number;
}) => {
  return useQuery<GUILogsResponse, ApiError>({
    queryKey: ['gui-logs', params],
    queryFn: () => api.get('/gui-logs', { params }).then((res) => res.data),
  });
};

export const useGUILogsSummary = () => {
  return useQuery<GUILogsSummary, ApiError>({
    queryKey: ['gui-logs-summary'],
    queryFn: () => api.get('/gui-logs/summary').then((res) => res.data),
  });
};

export const useCleanupGUILogs = () => {
  return useMutation<{ deleted_count: number; message: string }, ApiError, { retention_days?: number }>({
    mutationFn: (params) =>
      api.post('/gui-logs/cleanup', null, { params }).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['gui-logs'] });
      queryClient.invalidateQueries({ queryKey: ['gui-logs-summary'] });
    },
  });
};

export const useClearGUILogs = () => {
  return useMutation<{ deleted_count: number; message: string }, ApiError, void>({
    mutationFn: () => api.delete('/gui-logs').then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['gui-logs'] });
      queryClient.invalidateQueries({ queryKey: ['gui-logs-summary'] });
    },
  });
};

// ============================================================================
// Profile Config Validation API
// ============================================================================

export interface ValidationError {
  field: string;
  message: string;
  severity: 'error' | 'warning';
}

export interface ValidationResult {
  is_valid: boolean;
  errors: ValidationError[];
  warnings: ValidationError[];
}

export interface ConsistencyScoreBreakdown {
  os_platform: number;
  ua_os: number;
  webgl: number;
  protections: number;
  realistic_settings: number;
}

export interface ConsistencyScoreResult {
  score: number;
  grade: 'A' | 'B' | 'C' | 'D' | 'F';
  breakdown: ConsistencyScoreBreakdown;
  recommendations: string[];
}

export const useValidateConfig = () => {
  return useMutation<ValidationResult, ApiError, { config: Record<string, unknown> }>({
    mutationFn: (data) => api.post('/profiles/validate-config', data).then((res) => res.data),
  });
};

export const useConsistencyScore = () => {
  return useMutation<ConsistencyScoreResult, ApiError, { config: Record<string, unknown> }>({
    mutationFn: (data) => api.post('/profiles/consistency-score', data).then((res) => res.data),
  });
};

// ============================================================================
// Profile Templates API
// ============================================================================

export interface ProfileTemplate {
  id: string;
  name: string;
  description: string;
  category: string;
  config: Record<string, unknown>;
}

export interface TemplatesResponse {
  templates: ProfileTemplate[];
}

export const useProfileTemplates = (category?: string) => {
  return useQuery<TemplatesResponse, ApiError>({
    queryKey: ['profile-templates', category],
    queryFn: () => api.get('/profiles/templates', { params: category ? { category } : undefined }).then((res) => res.data),
  });
};

export const useCreateFromTemplate = () => {
  return useMutation<Profile, ApiError, { template_id: string; name: string; group_name?: string }>({
    mutationFn: (data) => api.post('/profiles/from-template', data).then((res) => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

// ============================================================================
// Test Platforms API
// ============================================================================

export interface TestPlatform {
  id: string;
  name: string;
  url: string;
  description: string;
  timeout_seconds: number;
  requires_interaction: boolean;
  fallback_group: number;
}

export interface TestPlatformsResponse {
  platforms: TestPlatform[];
}

export const useTestPlatforms = () => {
  return useQuery<TestPlatformsResponse, ApiError>({
    queryKey: ['test-platforms'],
    queryFn: () => api.get('/profiles/test-platforms').then((res) => res.data),
  });
};

// ============================================================================
// IP Geolocation API
// ============================================================================

export interface GeoLocationResult {
  ip: string;
  country: string;
  country_code: string;
  region: string;
  city: string;
  timezone: string;
  latitude: number;
  longitude: number;
  isp: string;
  suggested_locale: string;
  suggested_language: string;
}

export const useIPGeolocation = (ip?: string) => {
  return useQuery<GeoLocationResult, ApiError>({
    queryKey: ['ip-geolocation', ip],
    queryFn: () => api.get('/profiles/ip-geolocation', { params: ip ? { ip } : undefined }).then((res) => res.data),
    enabled: false, // Manual trigger
  });
};

export const useFillFromIP = () => {
  return useMutation<{ config: Record<string, unknown>; geolocation: GeoLocationResult }, ApiError, { config: Record<string, unknown>; ip?: string }>({
    mutationFn: (data) => api.post('/profiles/fill-from-ip', data).then((res) => res.data),
  });
};

// ============================================================================
// Fingerprint Tests History API
// ============================================================================

export interface FingerprintTestHistoryItem {
  test_id: string;
  test_url: string;
  tested_at: number;
  total_tests: number;
  passed: number;
  failed: number;
  pass_rate: number;
  script_loaded: boolean;
  navigator_overridden: boolean;
  webgl_poisoned: boolean;
  canvas_protected: boolean;
  audio_protected: boolean;
  media_protected: boolean;
  error: string | null;
}

export interface FingerprintTestsResponse {
  profile_id: string;
  items: FingerprintTestHistoryItem[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface FingerprintDiffResult {
  profile_id: string;
  baseline_test: FingerprintTestHistoryItem;
  comparison_test: FingerprintTestHistoryItem;
  improvements: string[];
  regressions: string[];
  unchanged: string[];
  pass_rate_change: number;
}

export const useFingerprintTests = (profileId: string, params?: { limit?: number; offset?: number }) => {
  return useQuery<FingerprintTestsResponse, ApiError>({
    queryKey: ['fingerprint-tests', profileId, params],
    queryFn: () => api.get(`/profiles/${profileId}/fingerprint-tests`, { params }).then((res) => res.data),
    enabled: !!profileId,
  });
};

export const useFingerprintDiff = (profileId: string, baselineId?: string, comparisonId?: string) => {
  return useQuery<FingerprintDiffResult | null, ApiError>({
    queryKey: ['fingerprint-diff', profileId, baselineId, comparisonId],
    queryFn: () => {
      const params: Record<string, string> = {};
      if (baselineId) params.baseline_id = baselineId;
      if (comparisonId) params.comparison_id = comparisonId;
      return api.get(`/profiles/${profileId}/fingerprint-diff`, { params }).then((res) => res.data);
    },
    enabled: !!profileId,
  });
};

// ============================================================================
// Comprehensive Multi-Platform Fingerprint Test API
// ============================================================================

export interface FeatureTestResultItem {
  setting: string;
  category: string;
  saved: unknown;
  actual: unknown;
  match: boolean;
}

export interface PlatformFeatureTestResult {
  platform_id: string;
  platform_name: string;
  url: string;
  success: boolean;
  error?: string;
  total_tests: number;
  passed: number;
  failed: number;
  pass_rate: number;
  script_loaded: boolean;
  navigator_overridden: boolean;
  webgl_poisoned: boolean;
  canvas_protected: boolean;
  audio_protected: boolean;
  media_protected: boolean;
  clientrects_protected: boolean;
  fonts_protected: boolean;
  webrtc_protected: boolean;
  duration_ms: number;
  results: FeatureTestResultItem[];
}

export interface CategorySummary {
  category: string;
  total_features: number;
  total_tests: number;
  passed: number;
  failed: number;
  pass_rate: number;
  features: string[];
}

export interface FeatureMatrixRow {
  setting: string;
  category: string;
  saved_value: unknown;
  platform_results: Record<string, boolean>;  // platform_id -> pass/fail
}

export interface ComprehensiveTestResponse {
  profile_id: string;
  profile_name: string;
  total_features: number;
  total_platforms: number;
  total_tests: number;
  overall_passed: number;
  overall_failed: number;
  overall_pass_rate: number;
  protection_summary: Record<string, Record<string, boolean>>;  // platform_id -> {system: active}
  category_summaries: CategorySummary[];
  feature_matrix: FeatureMatrixRow[];
  failed_features: Array<Record<string, unknown>>;
  platform_results: PlatformFeatureTestResult[];
  tested_at: number;
  test_ids: string[];
}

export const useComprehensiveTest = () => {
  return useMutation<ComprehensiveTestResponse, ApiError, { profileId: string; timeoutSeconds?: number }>({
    mutationFn: ({ profileId, timeoutSeconds }) => {
      const params = new URLSearchParams();
      if (timeoutSeconds) params.append('timeout_seconds', timeoutSeconds.toString());
      const queryStr = params.toString();
      return api.post(`/profiles/${profileId}/comprehensive-test${queryStr ? `?${queryStr}` : ''}`).then((res) => res.data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fingerprint-tests'] });
    },
  });
};

export const useComprehensiveTestByName = () => {
  return useMutation<ComprehensiveTestResponse, ApiError, { profileName: string; timeoutSeconds?: number }>({
    mutationFn: ({ profileName, timeoutSeconds }) => {
      const params = new URLSearchParams();
      if (timeoutSeconds) params.append('timeout_seconds', timeoutSeconds.toString());
      const queryStr = params.toString();
      return api.post(`/profiles/by-name/${encodeURIComponent(profileName)}/comprehensive-test${queryStr ? `?${queryStr}` : ''}`).then((res) => res.data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fingerprint-tests'] });
    },
  });
};

// ============================================================================
// Comprehensive Test History (Matrix Results Storage)
// ============================================================================

export interface StoredComprehensiveTest {
  id: string;
  profile_id: string;
  tested_at: number;
  total_features: number;
  total_platforms: number;
  total_tests: number;
  overall_passed: number;
  overall_failed: number;
  overall_pass_rate: number;
  platform_results: PlatformFeatureTestResult[];
  feature_matrix: FeatureMatrixRow[];
}

export interface ComprehensiveTestHistoryResponse {
  tests: StoredComprehensiveTest[];
  total: number;
}

export const useComprehensiveTestHistory = (profileId: string, params?: { limit?: number; offset?: number }) => {
  return useQuery<ComprehensiveTestHistoryResponse, ApiError>({
    queryKey: ['comprehensive-test-history', profileId, params],
    queryFn: () => api.get(`/profiles/${profileId}/comprehensive-tests`, { params }).then((res) => res.data),
    enabled: !!profileId,
  });
};

// Get single fingerprint test with full results
export interface FingerprintTestDetail {
  test_id: string;
  profile_id: string;
  test_url: string;
  tested_at: number;
  total_tests: number;
  passed: number;
  failed: number;
  pass_rate: number;
  script_loaded: boolean;
  navigator_overridden: boolean;
  webgl_poisoned: boolean;
  canvas_protected: boolean;
  audio_protected: boolean;
  media_protected: boolean;
  results: Array<Record<string, unknown>>;
  error: string | null;
}

export const useFingerprintTestDetail = (profileId: string, testId: string) => {
  return useQuery<FingerprintTestDetail, ApiError>({
    queryKey: ['fingerprint-test-detail', profileId, testId],
    queryFn: () => api.get(`/profiles/${profileId}/fingerprint-tests/${testId}`).then((res) => res.data),
    enabled: !!profileId && !!testId,
  });
};

// Rebuild comprehensive test matrix from stored test IDs
export const useRebuildComprehensiveTestMatrix = () => {
  return useMutation<ComprehensiveTestResponse, ApiError, { profileId: string; testIds: string[] }>({
    mutationFn: ({ profileId, testIds }) =>
      api.post(`/profiles/${profileId}/comprehensive-tests/matrix`, { test_ids: testIds }).then((res) => res.data),
  });
};

// ============================================================================
// Advanced Presets API (M4 Advanced Anti-Detection Features)
// ============================================================================

export interface TLSFingerprintPreset {
  id: string;
  name: string;
  description: string | null;
  browser_type: string;
  browser_version: string | null;
  os_type: string;
  ja3_string: string | null;
  ja4_string: string | null;
  http2_fingerprint: string | null;
  cipher_suites: string[] | null;
  extensions: string[] | null;
  is_default: boolean | null;
}

export interface ClientHintsPreset {
  id: string;
  name: string;
  description: string | null;
  browser_type: string;
  browser_version: string;
  os_type: string;
  sec_ch_ua: string;
  sec_ch_ua_mobile: boolean;
  sec_ch_ua_platform: string;
  sec_ch_ua_platform_version: string | null;
  sec_ch_ua_arch: string | null;
  sec_ch_ua_bitness: string | null;
  sec_ch_ua_model: string | null;
  sec_ch_ua_full_version_list: string | null;
  is_default: boolean | null;
}

export interface WebGPUPreset {
  id: string;
  name: string;
  description: string | null;
  vendor_id: string;
  device_id: string;
  vendor: string;
  architecture: string | null;
  gpu_description: string | null;
  features: string[] | null;
  limits: Record<string, unknown> | null;
  is_default: boolean | null;
}

export interface SpeechVoicesPreset {
  id: string;
  name: string;
  os_type: string;
  locale: string;
  voices: Array<{ name: string; lang: string; localService: boolean; default: boolean }>;
  is_default: boolean | null;
}

export interface MediaCodecsPreset {
  id: string;
  name: string;
  browser_type: string;
  os_type: string;
  audio_codecs: string[];
  video_codecs: string[];
  h265_supported: boolean | null;
  av1_supported: boolean | null;
  is_default: boolean | null;
}

export interface AdvancedPresetsResponse {
  tls_fingerprints: TLSFingerprintPreset[];
  client_hints: ClientHintsPreset[];
  webgpu: WebGPUPreset[];
  speech_voices: SpeechVoicesPreset[];
  media_codecs: MediaCodecsPreset[];
}

export interface AdvancedFeaturesConfig {
  automation?: {
    enabled?: boolean;
    hide_webdriver?: boolean;
    hide_chrome_cdc?: boolean;
    hide_chrome_driver?: boolean;
    hide_selenium?: boolean;
    hide_puppeteer?: boolean;
    hide_playwright?: boolean;
    fake_plugins?: boolean;
    fake_plugins_count?: number;
    fake_mime_types?: boolean;
    fake_chrome_runtime?: boolean;
    fake_chrome_app?: boolean;
    notification_permission?: 'prompt' | 'granted' | 'denied';
  };
  client_hints?: {
    enabled?: boolean;
    platform?: string;
    platform_version?: string;
    architecture?: string;
    bitness?: string;
    mobile?: boolean;
    brands?: Array<{ brand: string; version: string }>;
    full_version_list?: Array<{ brand: string; version: string }>;
    model?: string;
    wow64?: boolean;
    preset_id?: string | null;
    sec_ch_ua?: string;
    sec_ch_ua_full_version_list?: string;
  };
  webgpu?: {
    enabled?: boolean;
    vendor?: string;
    architecture?: string;
    description?: string;
    vendor_id?: string;
    device_id?: string;
    features?: string[];
    limits?: Record<string, unknown>;
    noise_enabled?: boolean;
    noise_level?: number;
  };
  tls_fingerprint?: {
    enabled?: boolean;
    preset_id?: string | null;
    target_browser?: 'chrome' | 'firefox' | 'safari' | 'edge';
    target_version?: string;
    target_os?: 'windows' | 'macos' | 'linux' | 'android' | 'ios';
  };
  port_scan_protection?: {
    enabled?: boolean;
    block_localhost?: boolean;
    block_private_networks?: boolean;
    block_link_local?: boolean;
    blocked_ports?: number[];
    allowed_ports?: number[];
    whitelist_domains?: string[];
    fail_silently?: boolean;
  };
  battery?: {
    enabled?: boolean;
    level?: number;
    charging?: boolean;
    charging_time?: number;
    discharging_time?: number;
    randomize_on_session?: boolean;
  };
  network_info?: {
    enabled?: boolean;
    effective_type?: '2g' | '3g' | '4g' | 'slow-2g';
    type?: string;
    downlink?: number;
    downlink_max?: number;
    rtt?: number;
    save_data?: boolean;
  };
  sensors?: {
    enabled?: boolean;
    accelerometer?: { enabled?: boolean; x?: number; y?: number; z?: number };
    gyroscope?: { enabled?: boolean; x?: number; y?: number; z?: number };
    magnetometer?: { enabled?: boolean; x?: number; y?: number; z?: number };
    device_orientation?: { enabled?: boolean; alpha?: number; beta?: number; gamma?: number };
    device_motion?: { enabled?: boolean; acceleration?: number; interval?: number };
  };
  preferences?: {
    enabled?: boolean;
    color_scheme?: 'light' | 'dark' | 'no-preference';
    reduced_motion?: 'reduce' | 'no-preference';
    contrast?: 'more' | 'less' | 'no-preference';
    reduced_transparency?: 'reduce' | 'no-preference';
    reduced_data?: 'reduce' | 'no-preference';
  };
  permissions?: {
    enabled?: boolean;
    geolocation?: 'prompt' | 'granted' | 'denied';
    notifications?: 'prompt' | 'granted' | 'denied';
    camera?: 'prompt' | 'granted' | 'denied';
    microphone?: 'prompt' | 'granted' | 'denied';
    midi?: 'prompt' | 'granted' | 'denied';
    clipboard_read?: 'prompt' | 'granted' | 'denied';
  };
  speech_synthesis?: {
    enabled?: boolean;
    match_os?: boolean;
    voices?: Array<{ name: string; lang: string; localService: boolean; default: boolean }>;
    preset_id?: string | null;
  };
  drm?: {
    enabled?: boolean;
    widevine_enabled?: boolean;
    widevine_level?: 'L1' | 'L2' | 'L3';
    playready_enabled?: boolean;
    fairplay_enabled?: boolean;
    clearkey_enabled?: boolean;
  };
  privacy_mode?: {
    enabled?: boolean;
    hide_reduced_storage?: boolean;
    fake_storage_estimate?: boolean;
    fake_storage_quota_bytes?: number;
    fake_storage_usage_bytes?: number;
    normalize_indexeddb?: boolean;
    normalize_service_workers?: boolean;
  };
  display?: {
    enabled?: boolean;
    color_depth?: number;
    pixel_depth?: number;
    color_gamut?: 'srgb' | 'p3' | 'rec2020';
    hdr_enabled?: boolean;
    dynamic_range?: 'standard' | 'high';
  };
  hardware_noise?: {
    enabled?: boolean;
    canvas_noise?: number;
    webgl_noise?: number;
    audio_noise?: number;
    webgpu_noise?: number;
    clientrects_noise?: number;
    use_session_seed?: boolean;
    use_profile_seed?: boolean;
  };
  media_codecs?: {
    enabled?: boolean;
    preset_id?: string | null;
    h264_supported?: boolean;
    h265_supported?: boolean;
    vp8_supported?: boolean;
    vp9_supported?: boolean;
    av1_supported?: boolean;
    aac_supported?: boolean;
    opus_supported?: boolean;
    vorbis_supported?: boolean;
    mp3_supported?: boolean;
    flac_supported?: boolean;
  };
  keyboard_layout?: {
    enabled?: boolean;
    layout?: string;
    language?: string;
  };
  dns?: {
    enabled?: boolean;
    resolver?: 'auto' | 'system' | 'custom' | 'doh';
    custom_servers?: string[];
    doh_enabled?: boolean;
    doh_provider?: 'cloudflare' | 'google' | 'quad9' | 'custom';
    doh_url?: string | null;
    prevent_dns_leak?: boolean;
  };
  cookie_robot?: {
    enabled?: boolean;
    auto_warm_on_create?: boolean;
    warm_on_schedule?: boolean;
    warm_interval_hours?: number;
    use_default_sites?: boolean;
    custom_sites?: string[];
  };
}

export interface AdvancedConfigValidation {
  valid: boolean;
  errors: string[] | null;
  warnings: string[] | null;
}

export const useAdvancedPresets = () => {
  return useQuery<AdvancedPresetsResponse, ApiError>({
    queryKey: ['advanced-presets'],
    queryFn: () => api.get('/advanced-presets').then((res) => res.data),
  });
};

export const useTLSFingerprintPresets = () => {
  return useQuery<TLSFingerprintPreset[], ApiError>({
    queryKey: ['advanced-presets-tls'],
    queryFn: () => api.get('/advanced-presets/tls').then((res) => res.data),
  });
};

export const useClientHintsPresets = () => {
  return useQuery<ClientHintsPreset[], ApiError>({
    queryKey: ['advanced-presets-client-hints'],
    queryFn: () => api.get('/advanced-presets/client-hints').then((res) => res.data),
  });
};

export const useWebGPUPresets = () => {
  return useQuery<WebGPUPreset[], ApiError>({
    queryKey: ['advanced-presets-webgpu'],
    queryFn: () => api.get('/advanced-presets/webgpu').then((res) => res.data),
  });
};

export const useSpeechVoicesPresets = () => {
  return useQuery<SpeechVoicesPreset[], ApiError>({
    queryKey: ['advanced-presets-speech'],
    queryFn: () => api.get('/advanced-presets/speech').then((res) => res.data),
  });
};

export const useMediaCodecsPresets = () => {
  return useQuery<MediaCodecsPreset[], ApiError>({
    queryKey: ['advanced-presets-media'],
    queryFn: () => api.get('/advanced-presets/media').then((res) => res.data),
  });
};

export const useAdvancedDefaults = () => {
  return useQuery<AdvancedFeaturesConfig, ApiError>({
    queryKey: ['advanced-presets-defaults'],
    queryFn: () => api.get('/advanced-presets/defaults').then((res) => res.data),
  });
};

export const useValidateAdvancedConfig = () => {
  return useMutation<AdvancedConfigValidation, ApiError, AdvancedFeaturesConfig>({
    mutationFn: (config) =>
      api.post('/advanced-presets/validate', config).then((res) => res.data),
  });
};
