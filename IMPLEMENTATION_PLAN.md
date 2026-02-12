# Super Browser - Complete Implementation Plan

**Version:** 1.0
**Date:** 2026-01-29
**Status:** Ready for Development

---

## Executive Summary

This plan covers implementing **ALL missing features** to achieve full parity between:
- Backend API (56+ endpoints)
- Frontend GUI (currently partial)
- Planned documentation (specs M0-M4)

---

## Current State Analysis

### Backend Status (M0-M3 Complete, M4 Placeholder)

| Component | Status | Endpoints |
|-----------|--------|-----------|
| Health | ✅ Complete | 2 |
| Profiles | ✅ Complete | 12 |
| Sessions/Cookies | ✅ Complete | 6 |
| Bookmarks | ✅ Complete | 8 |
| Extension Packs | ✅ Complete | 8 |
| Anti-Detection | ✅ Complete | 10 |
| DNS Resolvers | ✅ Complete | 8 |
| TLS Profiles | ✅ Complete | 6 |
| Native Shim | ⚠️ Placeholder | 7 |
| OS Helper | ⚠️ Placeholder | 8 |
| Logs/Audit | ⚠️ Stub (empty) | 2 |
| **Total** | | **77** |

### Frontend Status

| Page | Exists | Backend Integration | Gap |
|------|--------|---------------------|-----|
| Dashboard | ✅ | ✅ Partial | Stats only |
| Profiles | ✅ | ✅ Full | - |
| ProfileDetail | ✅ | ⚠️ Partial | Missing bookmarks, extensions, sessions tabs |
| Proxies | ✅ | ❌ None | **No backend proxy API** |
| Cookies | ✅ | ❌ None | Needs session API integration |
| Tags | ✅ | ✅ Full | - |
| Settings | ✅ | ❌ None | Needs config API |
| Sync | ✅ | ✅ Full | Cloud sync server |
| **Anti-Detection** | ❌ Missing | - | Need full page |
| **Extensions** | ❌ Missing | - | Need full page |
| **Bookmarks** | ❌ Missing | - | Need per-profile integration |
| **Sessions** | ❌ Missing | - | Need export/import UI |
| **DNS Resolvers** | ❌ Missing | - | Need full page |
| **TLS Profiles** | ❌ Missing | - | Need full page |
| **Native Shim** | ❌ Missing | - | Need status/control page |
| **OS Helper** | ❌ Missing | - | Need actions page |
| **Logs/Audit** | ❌ Missing | - | Need viewer page |

---

## Implementation Phases

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    IMPLEMENTATION ROADMAP                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Phase 1: API Hooks & Core Pages        ████████░░░░░░░░░░░░░  Week 1-2     │
│  Phase 2: Profile Features Integration   ░░░░░░░░████████░░░░░  Week 3-4     │
│  Phase 3: Advanced Features Pages       ░░░░░░░░░░░░░░░░████░░  Week 5-6     │
│  Phase 4: Native & Observability        ░░░░░░░░░░░░░░░░░░░░██  Week 7-8     │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# Phase 1: API Hooks & Core Pages (Week 1-2)

## 1.1 Add Missing API Hooks

**File:** `gui/src/lib/api.ts`

### Sessions API Hooks
```typescript
// Add these hooks to api.ts

// Sessions Export/Import
export const useExportSession = () => {
  return useMutation<{ export_path: string }, ApiError, { profile_id: string; include_user_data_dir?: boolean }>({
    mutationFn: (data) => api.post('/sessions/export', data).then(res => res.data),
  });
};

export const useImportSession = () => {
  return useMutation<{ imported_profile_id: string }, ApiError, FormData>({
    mutationFn: (formData) => api.post('/sessions/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    }).then(res => res.data),
  });
};

export const useRestoreSession = () => {
  return useMutation({
    mutationFn: (data: { profile_id: string; export_path: string }) =>
      api.post('/sessions/restore', data).then(res => res.data),
  });
};

// Profile Cookies
export const useProfileCookies = (profileId: string) => {
  return useQuery({
    queryKey: ['profile-cookies', profileId],
    queryFn: () => api.get(`/profiles/${profileId}/cookies`).then(res => res.data),
    enabled: !!profileId,
  });
};

export const useImportCookies = () => {
  return useMutation({
    mutationFn: ({ profileId, formData }: { profileId: string; formData: FormData }) =>
      api.post(`/profiles/${profileId}/cookies/import`, formData).then(res => res.data),
  });
};

export const useExportCookies = () => {
  return useMutation({
    mutationFn: ({ profileId, format }: { profileId: string; format: string }) =>
      api.post(`/profiles/${profileId}/cookies/export`, { format }).then(res => res.data),
  });
};
```

### Bookmarks API Hooks
```typescript
// Bookmarks
export interface Bookmark {
  id: string;
  profile_id: string;
  title: string;
  url: string;
  folder: string | null;
  position: number;
  created_at: number;
}

export const useProfileBookmarks = (profileId: string, params?: { folder?: string; limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['profile-bookmarks', profileId, params],
    queryFn: () => api.get(`/profiles/${profileId}/bookmarks`, { params }).then(res => res.data),
    enabled: !!profileId,
  });
};

export const useBookmarkFolders = (profileId: string) => {
  return useQuery({
    queryKey: ['bookmark-folders', profileId],
    queryFn: () => api.get(`/profiles/${profileId}/bookmarks/folders`).then(res => res.data),
    enabled: !!profileId,
  });
};

export const useCreateBookmark = () => {
  return useMutation({
    mutationFn: ({ profileId, data }: { profileId: string; data: Partial<Bookmark> }) =>
      api.post(`/profiles/${profileId}/bookmarks`, data).then(res => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
    },
  });
};

export const useUpdateBookmark = () => {
  return useMutation({
    mutationFn: ({ profileId, bookmarkId, data }: { profileId: string; bookmarkId: string; data: Partial<Bookmark> }) =>
      api.put(`/profiles/${profileId}/bookmarks/${bookmarkId}`, data).then(res => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
    },
  });
};

export const useDeleteBookmark = () => {
  return useMutation({
    mutationFn: ({ profileId, bookmarkId }: { profileId: string; bookmarkId: string }) =>
      api.delete(`/profiles/${profileId}/bookmarks/${bookmarkId}`),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
    },
  });
};

export const useBulkCreateBookmarks = () => {
  return useMutation({
    mutationFn: ({ profileId, bookmarks }: { profileId: string; bookmarks: Partial<Bookmark>[] }) =>
      api.post(`/profiles/${profileId}/bookmarks/bulk`, { bookmarks }).then(res => res.data),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-bookmarks', profileId] });
    },
  });
};
```

### Extension Packs API Hooks
```typescript
// Extension Packs
export interface ExtensionPack {
  id: string;
  name: string;
  description: string | null;
  extensions: { id: string; name: string; path: string }[];
  created_at: number;
  updated_at: number;
}

export const useExtensionPacks = (params?: { limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['extension-packs', params],
    queryFn: () => api.get('/extension-packs', { params }).then(res => res.data),
  });
};

export const useExtensionPack = (packId: string) => {
  return useQuery({
    queryKey: ['extension-pack', packId],
    queryFn: () => api.get(`/extension-packs/${packId}`).then(res => res.data),
    enabled: !!packId,
  });
};

export const useCreateExtensionPack = () => {
  return useMutation({
    mutationFn: (data: Partial<ExtensionPack>) =>
      api.post('/extension-packs', data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['extension-packs'] });
    },
  });
};

export const useUpdateExtensionPack = () => {
  return useMutation({
    mutationFn: ({ packId, data }: { packId: string; data: Partial<ExtensionPack> }) =>
      api.put(`/extension-packs/${packId}`, data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['extension-packs'] });
    },
  });
};

export const useDeleteExtensionPack = () => {
  return useMutation({
    mutationFn: (packId: string) => api.delete(`/extension-packs/${packId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['extension-packs'] });
    },
  });
};

// Profile Extension Pack Association
export const useProfileExtensionPacks = (profileId: string) => {
  return useQuery({
    queryKey: ['profile-extension-packs', profileId],
    queryFn: () => api.get(`/profiles/${profileId}/extension-packs`).then(res => res.data),
    enabled: !!profileId,
  });
};

export const useAttachExtensionPack = () => {
  return useMutation({
    mutationFn: ({ profileId, packId }: { profileId: string; packId: string }) =>
      api.post(`/profiles/${profileId}/extension-packs/${packId}`),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-extension-packs', profileId] });
    },
  });
};

export const useDetachExtensionPack = () => {
  return useMutation({
    mutationFn: ({ profileId, packId }: { profileId: string; packId: string }) =>
      api.delete(`/profiles/${profileId}/extension-packs/${packId}`),
    onSuccess: (_, { profileId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile-extension-packs', profileId] });
    },
  });
};
```

### Anti-Detection Policies (Complete CRUD)
```typescript
// Add missing hooks for Anti-Detection
export const useUpdateAntiDetectionPolicy = () => {
  return useMutation({
    mutationFn: ({ policyId, data }: { policyId: string; data: Partial<AntiDetectionPolicy> }) =>
      api.put(`/anti-detection/policies/${policyId}`, data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['anti-detection-policies'] });
    },
  });
};

export const useDeleteAntiDetectionPolicy = () => {
  return useMutation({
    mutationFn: (policyId: string) => api.delete(`/anti-detection/policies/${policyId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['anti-detection-policies'] });
    },
  });
};

export const useTestAntiDetection = () => {
  return useMutation({
    mutationFn: (data: { profile_id?: string; overrides?: Record<string, unknown> }) =>
      api.post('/anti-detection/test', data).then(res => res.data),
  });
};

export const useValidateAntiDetection = () => {
  return useMutation({
    mutationFn: (config: Record<string, unknown>) =>
      api.post('/anti-detection/validate', { config }).then(res => res.data),
  });
};

export const useGenerateAntiDetectScript = () => {
  return useMutation({
    mutationFn: (data: { policy_id?: string; techniques?: Record<string, unknown> }) =>
      api.post('/anti-detection/generate-script', data).then(res => res.data),
  });
};
```

### DNS Resolvers API Hooks
```typescript
// DNS Resolvers
export interface DNSResolver {
  id: string;
  name: string;
  resolver_type: string;
  servers: string[];
  doh_url: string | null;
  enabled: boolean;
  created_at: number;
}

export const useDNSResolvers = () => {
  return useQuery({
    queryKey: ['dns-resolvers'],
    queryFn: () => api.get('/dns-resolvers').then(res => res.data),
  });
};

export const useDNSResolver = (resolverId: string) => {
  return useQuery({
    queryKey: ['dns-resolver', resolverId],
    queryFn: () => api.get(`/dns-resolvers/${resolverId}`).then(res => res.data),
    enabled: !!resolverId,
  });
};

export const useDNSResolverPresets = () => {
  return useQuery({
    queryKey: ['dns-resolver-presets'],
    queryFn: () => api.get('/dns-resolvers/presets').then(res => res.data),
  });
};

export const useCreateDNSResolver = () => {
  return useMutation({
    mutationFn: (data: Partial<DNSResolver>) =>
      api.post('/dns-resolvers', data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dns-resolvers'] });
    },
  });
};

export const useCreateDNSResolverFromPreset = () => {
  return useMutation({
    mutationFn: (data: { preset: string; name: string }) =>
      api.post('/dns-resolvers/from-preset', data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dns-resolvers'] });
    },
  });
};

export const useUpdateDNSResolver = () => {
  return useMutation({
    mutationFn: ({ resolverId, data }: { resolverId: string; data: Partial<DNSResolver> }) =>
      api.put(`/dns-resolvers/${resolverId}`, data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dns-resolvers'] });
    },
  });
};

export const useDeleteDNSResolver = () => {
  return useMutation({
    mutationFn: (resolverId: string) => api.delete(`/dns-resolvers/${resolverId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dns-resolvers'] });
    },
  });
};

export const useTestDNSResolver = () => {
  return useMutation({
    mutationFn: (resolverId: string) =>
      api.post(`/dns-resolvers/${resolverId}/test`).then(res => res.data),
  });
};
```

### TLS Profiles API Hooks
```typescript
// TLS Profiles
export interface TLSProfile {
  id: string;
  name: string;
  ja3_string: string | null;
  cipher_suites: string[];
  extensions: string[];
  curves: string[];
  created_at: number;
}

export const useTLSProfiles = () => {
  return useQuery({
    queryKey: ['tls-profiles'],
    queryFn: () => api.get('/tls-profiles').then(res => res.data),
  });
};

export const useTLSProfile = (profileId: string) => {
  return useQuery({
    queryKey: ['tls-profile', profileId],
    queryFn: () => api.get(`/tls-profiles/${profileId}`).then(res => res.data),
    enabled: !!profileId,
  });
};

export const useCreateTLSProfile = () => {
  return useMutation({
    mutationFn: (data: Partial<TLSProfile>) =>
      api.post('/tls-profiles', data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tls-profiles'] });
    },
  });
};

export const useUpdateTLSProfile = () => {
  return useMutation({
    mutationFn: ({ profileId, data }: { profileId: string; data: Partial<TLSProfile> }) =>
      api.put(`/tls-profiles/${profileId}`, data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tls-profiles'] });
    },
  });
};

export const useDeleteTLSProfile = () => {
  return useMutation({
    mutationFn: (profileId: string) => api.delete(`/tls-profiles/${profileId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tls-profiles'] });
    },
  });
};

export const useTestTLSProfile = () => {
  return useMutation({
    mutationFn: (profileId: string) =>
      api.post(`/tls-profiles/${profileId}/test`).then(res => res.data),
  });
};
```

### Native Shim API Hooks
```typescript
// Native Shim
export interface NativeShimStatus {
  running: boolean;
  version: string | null;
  port_range: { start: number; end: number };
  active_endpoints: number;
}

export const useNativeShimStatus = () => {
  return useQuery({
    queryKey: ['native-shim-status'],
    queryFn: () => api.get('/native-shim/status').then(res => res.data),
    refetchInterval: 10000,
  });
};

export const useStartNativeShim = () => {
  return useMutation({
    mutationFn: () => api.post('/native-shim/start').then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['native-shim-status'] });
    },
  });
};

export const useStopNativeShim = () => {
  return useMutation({
    mutationFn: () => api.post('/native-shim/stop').then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['native-shim-status'] });
    },
  });
};

export const useNativeShimEndpoints = () => {
  return useQuery({
    queryKey: ['native-shim-endpoints'],
    queryFn: () => api.get('/native-shim/endpoints').then(res => res.data),
  });
};

export const useCreateNativeShimEndpoint = () => {
  return useMutation({
    mutationFn: (data: { profile_id: string; tls_profile_id?: string; dns_resolver_id?: string }) =>
      api.post('/native-shim/endpoints', data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['native-shim-endpoints'] });
    },
  });
};

export const useDeleteNativeShimEndpoint = () => {
  return useMutation({
    mutationFn: (profileId: string) => api.delete(`/native-shim/endpoints/${profileId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['native-shim-endpoints'] });
    },
  });
};
```

### OS Helper API Hooks
```typescript
// OS Helper
export interface OSHelperStatus {
  available: boolean;
  version: string | null;
  admin_rights: boolean;
}

export interface NetworkAdapter {
  name: string;
  mac_address: string;
  description: string;
  status: string;
}

export interface OSHelperAction {
  id: string;
  action_type: string;
  profile_id: string | null;
  original_value: string;
  new_value: string;
  status: string;
  created_at: number;
  rolled_back_at: number | null;
}

export const useOSHelperStatus = () => {
  return useQuery({
    queryKey: ['os-helper-status'],
    queryFn: () => api.get('/os-helper/status').then(res => res.data),
    refetchInterval: 30000,
  });
};

export const useNetworkAdapters = () => {
  return useQuery({
    queryKey: ['network-adapters'],
    queryFn: () => api.get('/os-helper/adapters').then(res => res.data),
  });
};

export const useChangeMACAddress = () => {
  return useMutation({
    mutationFn: (data: { adapter_name: string; new_mac?: string; profile_id?: string }) =>
      api.post('/os-helper/mac-change', data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
      queryClient.invalidateQueries({ queryKey: ['network-adapters'] });
    },
  });
};

export const useChangeDeviceName = () => {
  return useMutation({
    mutationFn: (data: { new_name: string; profile_id?: string }) =>
      api.post('/os-helper/device-name', data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
    },
  });
};

export const useManageFirewallRule = () => {
  return useMutation({
    mutationFn: (data: { action: 'add' | 'remove'; rule_name: string; program_path?: string; profile_id?: string }) =>
      api.post('/os-helper/firewall-rules', data).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
    },
  });
};

export const useOSHelperActions = (params?: { profile_id?: string; action_type?: string }) => {
  return useQuery({
    queryKey: ['os-helper-actions', params],
    queryFn: () => api.get('/os-helper/actions', { params }).then(res => res.data),
  });
};

export const useRollbackAction = () => {
  return useMutation({
    mutationFn: (actionId: string) =>
      api.post(`/os-helper/actions/${actionId}/rollback`).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
    },
  });
};

export const useRollbackProfileActions = () => {
  return useMutation({
    mutationFn: (profileId: string) =>
      api.post(`/os-helper/profiles/${profileId}/rollback`).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['os-helper-actions'] });
    },
  });
};
```

### Logs & Audit API Hooks
```typescript
// Logs & Audit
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

export interface AuditEvent {
  id: string;
  ts: number;
  event_type: string;
  actor: string;
  profile_id: string | null;
  details_json: Record<string, unknown>;
}

export const useLogs = (params?: {
  level?: string;
  from_ts?: number;
  to_ts?: number;
  service?: string;
  profile_id?: string;
  limit?: number;
  offset?: number;
}) => {
  return useQuery({
    queryKey: ['logs', params],
    queryFn: () => api.get('/logs', { params }).then(res => res.data),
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
  return useQuery({
    queryKey: ['audit-events', params],
    queryFn: () => api.get('/audit', { params }).then(res => res.data),
  });
};
```

### Bulk Profile Creation Hooks
```typescript
// Bulk Profile Operations
export const useBulkCreateProfiles = () => {
  return useMutation({
    mutationFn: (profiles: Partial<Profile>[]) =>
      api.post('/profiles/bulk', { profiles }).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

export const useBulkCreateProfilesFromCSV = () => {
  return useMutation({
    mutationFn: (formData: FormData) =>
      api.post('/profiles/bulk/csv', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      }).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    },
  });
};

// Health Detailed
export const useDetailedHealth = () => {
  return useQuery({
    queryKey: ['health-detailed'],
    queryFn: () => api.get('/health/detailed').then(res => res.data),
    refetchInterval: 60000,
  });
};
```

---

## 1.2 Create New Pages

### Anti-Detection Policies Page

**File:** `gui/src/pages/AntiDetectionPage.tsx`

Features:
- List all policies with search/filter
- Create policy dialog (from preset or custom)
- Edit policy (techniques, aggressiveness)
- Delete policy with confirmation
- Test policy button
- View generated script

### Extension Packs Page

**File:** `gui/src/pages/ExtensionsPage.tsx`

Features:
- List all extension packs
- Create pack (name, description, extensions list)
- Edit pack
- Delete pack
- View profiles using each pack

### DNS Resolvers Page

**File:** `gui/src/pages/DNSResolversPage.tsx`

Features:
- List resolvers with status
- Create from preset (Cloudflare, Google, etc.)
- Create custom resolver
- Edit resolver
- Test resolver connectivity
- Delete resolver

### TLS Profiles Page

**File:** `gui/src/pages/TLSProfilesPage.tsx`

Features:
- List TLS profiles
- Create profile (JA3 string, cipher suites)
- Edit profile
- Test TLS fingerprint
- Delete profile

### Logs & Audit Page

**File:** `gui/src/pages/LogsPage.tsx`

Features:
- Tab: Engine Logs
  - Filter by level, service, profile, date range
  - Real-time tail option
- Tab: Audit Events
  - Filter by event type, actor, profile
  - Timeline view

### Native Services Page

**File:** `gui/src/pages/NativeServicesPage.tsx`

Features:
- Native Shim status card (running/stopped, version)
- Start/Stop controls
- Active endpoints list
- OS Helper status card
- Network adapters list
- Recent actions with rollback buttons

---

## 1.3 Update Navigation

**File:** `gui/src/components/layout/Sidebar.tsx`

```typescript
const navItems = [
  { path: '/', icon: Home, label: 'Dashboard' },
  { path: '/profiles', icon: Users, label: 'Profiles' },
  { path: '/proxies', icon: Globe, label: 'Proxies' },
  { path: '/cookies', icon: Cookie, label: 'Cookies' },
  { path: '/tags', icon: Tag, label: 'Tags' },
  // NEW ITEMS:
  { path: '/anti-detection', icon: Shield, label: 'Anti-Detection' },
  { path: '/extensions', icon: Puzzle, label: 'Extensions' },
  { path: '/dns', icon: Server, label: 'DNS Resolvers' },
  { path: '/tls', icon: Lock, label: 'TLS Profiles' },
  { path: '/native', icon: Cpu, label: 'Native Services' },
  { path: '/logs', icon: FileText, label: 'Logs & Audit' },
  // EXISTING:
  { path: '/settings', icon: Settings, label: 'Settings' },
  { path: '/sync', icon: Cloud, label: 'Sync' },
];
```

**File:** `gui/src/App.tsx`

```typescript
// Add new routes:
<Route path="/anti-detection" element={<AntiDetectionPage />} />
<Route path="/extensions" element={<ExtensionsPage />} />
<Route path="/dns" element={<DNSResolversPage />} />
<Route path="/tls" element={<TLSProfilesPage />} />
<Route path="/native" element={<NativeServicesPage />} />
<Route path="/logs" element={<LogsPage />} />
```

---

# Phase 2: Profile Features Integration (Week 3-4)

## 2.1 Enhance ProfileDetailPage

Add tabs to ProfileDetailPage:
1. **General** (existing) - Name, group, tags, config
2. **Anti-Detection** (existing) - Policy selection
3. **Bookmarks** (NEW) - Bookmark management for this profile
4. **Cookies** (NEW) - View/import/export cookies
5. **Extensions** (NEW) - Attach/detach extension packs
6. **Sessions** (NEW) - Export/import sessions
7. **Network** (NEW) - TLS profile, DNS resolver selection

### Bookmarks Tab
```typescript
// Within ProfileDetailPage.tsx
<TabsContent value="bookmarks">
  <ProfileBookmarksTab profileId={id} />
</TabsContent>
```

**File:** `gui/src/components/profile/ProfileBookmarksTab.tsx`
- List bookmarks in tree view (by folder)
- Add bookmark dialog
- Import bookmarks from file
- Export bookmarks
- Bulk delete

### Cookies Tab
```typescript
<TabsContent value="cookies">
  <ProfileCookiesTab profileId={id} />
</TabsContent>
```

**File:** `gui/src/components/profile/ProfileCookiesTab.tsx`
- List cookies (domain, name, expiry)
- Filter by domain
- Import cookies (Netscape, JSON, Playwright format)
- Export cookies
- Delete individual/all cookies

### Extensions Tab
```typescript
<TabsContent value="extensions">
  <ProfileExtensionsTab profileId={id} />
</TabsContent>
```

**File:** `gui/src/components/profile/ProfileExtensionsTab.tsx`
- List attached packs
- Attach pack dropdown
- Detach pack button
- Quick link to create new pack

### Sessions Tab
```typescript
<TabsContent value="sessions">
  <ProfileSessionsTab profileId={id} />
</TabsContent>
```

**File:** `gui/src/components/profile/ProfileSessionsTab.tsx`
- Export session button (full or storage-state only)
- Import session file upload
- Restore from previous export
- Session history list

### Network Tab
```typescript
<TabsContent value="network">
  <ProfileNetworkTab profileId={id} />
</TabsContent>
```

**File:** `gui/src/components/profile/ProfileNetworkTab.tsx`
- TLS Profile selector
- DNS Resolver selector
- Proxy configuration (moved from config JSON)
- Native Shim endpoint status

---

## 2.2 Update CookiesPage

**File:** `gui/src/pages/CookiesPage.tsx`

Current: UI exists but no backend integration

Update to:
1. Profile selector dropdown
2. Load cookies for selected profile
3. Cookie table with filters
4. Import/Export buttons
5. Delete selected cookies

---

## 2.3 Create Sessions Page

**File:** `gui/src/pages/SessionsPage.tsx`

Features:
- List all session exports
- Export session for any profile
- Import session to create new profile
- Restore session to existing profile
- Delete old exports

---

# Phase 3: Advanced Features (Week 5-6)

## 3.1 Backend Fixes

### Fix Logs Endpoint
**File:** `src/api/routes/logs.py`

Currently returns empty. Implement:
1. Read from JSONL log files
2. Parse and filter by params
3. Return paginated results

### Fix Audit Endpoint
**File:** `src/api/routes/logs.py`

1. Ensure audit_repository writes work
2. Query audit_events table
3. Return filtered results

### Add Proxy API (Not Exists in Backend)

**File:** `src/api/routes/proxies.py` (NEW)

The frontend has a ProxiesPage but **no backend proxy API exists**!

Need to create:
```python
@router.get("/proxies")
@router.post("/proxies")
@router.get("/proxies/{id}")
@router.put("/proxies/{id}")
@router.delete("/proxies/{id}")
@router.post("/proxies/{id}/test")  # Test proxy connectivity
```

**Database Migration:** `src/db/migrations/0014_create_proxies.sql`
```sql
CREATE TABLE proxies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,  -- http, https, socks4, socks5
    host TEXT NOT NULL,
    port INTEGER NOT NULL,
    username TEXT,
    password TEXT,
    group_name TEXT,
    tags TEXT,  -- JSON array
    last_tested INTEGER,
    last_test_result TEXT,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);
CREATE INDEX idx_proxies_group ON proxies(group_name);
```

**Repository:** `src/db/proxy_repository.py`

**API Hooks:** Add to `gui/src/lib/api.ts`
```typescript
export const useProxies = () => {...}
export const useProxy = (id: string) => {...}
export const useCreateProxy = () => {...}
export const useUpdateProxy = () => {...}
export const useDeleteProxy = () => {...}
export const useTestProxy = () => {...}
```

---

## 3.2 Dashboard Enhancements

**File:** `gui/src/pages/Dashboard.tsx`

Add:
1. Native services status cards
2. Recent audit events
3. Quick actions (bulk start/stop)
4. System health detailed view

---

## 3.3 Settings Page Integration

**File:** `gui/src/pages/SettingsPage.tsx`

Integrate with backend:
1. Concurrency limits (soft/hard)
2. Default paths
3. API token management
4. NativeShim configuration
5. Logging levels

---

# Phase 4: Native & Observability (Week 7-8)

## 4.1 Complete Native Services Integration

### NativeShim Control
- Real-time status monitoring
- Endpoint allocation visualization
- Port pool status
- Error logging

### OS Helper Actions
- MAC address history
- Device name changes
- Firewall rule audit
- One-click rollback all

## 4.2 Build Native Executables (M4)

Placeholder components exist. Need actual builds:

1. **NativeShim (Rust)**
   - `native/network-shim/` - cargo build --release
   - Service registration

2. **OSHelper (Go)**
   - `native/os-helper/` - go build
   - PowerShell script bundling

## 4.3 E2E Testing

Add Playwright tests for all new pages:
- `gui/tests/e2e/anti-detection.spec.ts`
- `gui/tests/e2e/extensions.spec.ts`
- `gui/tests/e2e/dns-resolvers.spec.ts`
- `gui/tests/e2e/tls-profiles.spec.ts`
- `gui/tests/e2e/native-services.spec.ts`
- `gui/tests/e2e/logs.spec.ts`
- `gui/tests/e2e/sessions.spec.ts`

---

# File Change Summary

## New Files to Create

### Frontend Pages (7 files)
```
gui/src/pages/
├── AntiDetectionPage.tsx      (NEW)
├── ExtensionsPage.tsx         (NEW)
├── DNSResolversPage.tsx       (NEW)
├── TLSProfilesPage.tsx        (NEW)
├── NativeServicesPage.tsx     (NEW)
├── LogsPage.tsx               (NEW)
└── SessionsPage.tsx           (NEW)
```

### Frontend Components (6 files)
```
gui/src/components/profile/
├── ProfileBookmarksTab.tsx    (NEW)
├── ProfileCookiesTab.tsx      (NEW)
├── ProfileExtensionsTab.tsx   (NEW)
├── ProfileSessionsTab.tsx     (NEW)
└── ProfileNetworkTab.tsx      (NEW)
```

### Backend (if proxies needed) (3 files)
```
src/api/routes/proxies.py              (NEW)
src/db/proxy_repository.py             (NEW)
src/db/migrations/0014_create_proxies.sql (NEW)
```

## Files to Modify

### Frontend
```
gui/src/lib/api.ts             (+500 lines) - All new hooks
gui/src/App.tsx                (+10 lines)  - New routes
gui/src/components/layout/Sidebar.tsx (+20 lines) - New nav items
gui/src/pages/ProfileDetailPage.tsx (+200 lines) - New tabs
gui/src/pages/CookiesPage.tsx  (rewrite) - Backend integration
gui/src/pages/ProxiesPage.tsx  (rewrite) - Backend integration
gui/src/pages/SettingsPage.tsx (rewrite) - Backend integration
gui/src/pages/Dashboard.tsx    (+100 lines) - Enhanced stats
```

### Backend
```
src/api/routes/logs.py         (fix) - Implement actual query
src/api/main.py                (+5 lines) - Register proxy router if added
```

---

# Acceptance Criteria

## Phase 1 Complete When:
- [ ] All API hooks added to `api.ts`
- [ ] All new pages render without errors
- [ ] Navigation updated with all pages
- [ ] Can list data from all endpoints

## Phase 2 Complete When:
- [ ] ProfileDetailPage has all 7 tabs
- [ ] Bookmarks CRUD works per profile
- [ ] Cookies import/export works
- [ ] Extension packs can be attached/detached
- [ ] Sessions can be exported/imported

## Phase 3 Complete When:
- [ ] Logs page shows actual log data
- [ ] Audit page shows audit events
- [ ] Proxy API created and integrated
- [ ] Dashboard shows comprehensive status
- [ ] Settings page saves to backend

## Phase 4 Complete When:
- [ ] NativeShim can be controlled from GUI
- [ ] OS Helper actions visible and rollbackable
- [ ] All E2E tests pass
- [ ] Native executables build successfully

---

# Priority Order

```
1. api.ts hooks (CRITICAL - blocks everything)
2. AntiDetectionPage (HIGH - most requested)
3. ProfileDetailPage tabs (HIGH - core UX)
4. CookiesPage integration (HIGH - existing page)
5. ExtensionsPage (MEDIUM)
6. DNSResolversPage (MEDIUM)
7. TLSProfilesPage (MEDIUM)
8. LogsPage (MEDIUM)
9. NativeServicesPage (LOW - M4 dependent)
10. SessionsPage (LOW)
11. Proxy backend + page (LOW - not in original spec)
```

---

# Testing Checklist

For each new page:
- [ ] Unit tests for API hooks
- [ ] Component tests for page
- [ ] E2E test for happy path
- [ ] Error handling test
- [ ] Empty state test
- [ ] Loading state test

---

**Document Version:** 1.0
**Created:** 2026-01-29
**Author:** Implementation Planning Agent
