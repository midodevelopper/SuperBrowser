import { useState, useEffect, useRef, useMemo } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Save,
  Play,
  Square,
  RefreshCw,
  Cookie,
  Bookmark,
  Puzzle,
  Download,
  Upload,
  Plus,
  Trash2,
  Network,
  Fingerprint,
  Shuffle,
  Monitor,
  Cpu,
  Volume2,
  Type,
  Video,
  Globe,
  Settings2,
  FlaskConical,
  CheckCircle,
  XCircle,
  AlertCircle,
} from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import {
  useProfile,
  useUpdateProfile,
  useStartProfile,
  useStopProfile,
  useProfileStatus,
  useProfileCookies,
  useImportCookies,
  useExportCookies,
  useProfileBookmarks,
  useBookmarkFolders,
  useCreateBookmark,
  useDeleteBookmark,
  useDeleteAllBookmarks,
  useProfileExtensionPacks,
  useExtensionPacks,
  useAttachExtensionPack,
  useDetachExtensionPack,
  useExportSession,
  useRestoreSession,
  useTLSProfiles,
  useDNSResolvers,
  useTestFingerprint,
  useComprehensiveTest,
  useFingerprintTests,
  useRebuildComprehensiveTestMatrix,
  type UpdateProfileData,
  type AdvancedFeaturesConfig,
  type FingerprintTestResponse,
  type ComprehensiveTestResponse,
} from '@/lib/api';
import {
  USER_AGENTS,
  LOCALES,
  TIMEZONES,
  OPERATING_SYSTEMS,
  PLATFORMS,
  HARDWARE_CONCURRENCY_OPTIONS,
  DEVICE_MEMORY_OPTIONS,
  WEBRTC_MODES,
  WEBGL_VENDORS,
  WEBGL_RENDERERS,
  WEBGL_UNMASKED_VENDORS,
  WEBGL_UNMASKED_RENDERERS,
  SCREEN_RESOLUTIONS,
  generateRandomSeed,
  generateFingerprintFromSeed,
} from '@/lib/browser-presets';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Separator } from '@/components/ui/separator';
import { Switch } from '@/components/ui/switch';
import { Slider } from '@/components/ui/slider';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { ConfigValidation } from '@/components/ConfigValidation';
import { AdvancedSettingsPanel } from '@/components/advanced/AdvancedSettingsPanel';

export function ProfileDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const { data: profile, isLoading, refetch } = useProfile(id || '');
  const { data: status } = useProfileStatus(id || '', { enabled: !!id, refetchInterval: 15000 }); // Reduced polling
  const updateProfile = useUpdateProfile();
  const startProfile = useStartProfile();
  const stopProfile = useStopProfile();

  // Track active tab for lazy loading
  const [activeTab, setActiveTab] = useState('fingerprint');

  // Profile-specific data - lazy load based on active tab to reduce memory usage
  const { data: cookiesData, refetch: refetchCookies } = useProfileCookies(
    id || '', { enabled: activeTab === 'cookies' && !!id }
  );
  const { data: bookmarksData, refetch: refetchBookmarks } = useProfileBookmarks(
    id || '', undefined, { enabled: activeTab === 'bookmarks' && !!id }
  );
  const { data: bookmarkFoldersData } = useBookmarkFolders(
    id || '', { enabled: activeTab === 'bookmarks' && !!id }
  );
  const { data: profileExtPacks, refetch: refetchProfileExtPacks } = useProfileExtensionPacks(
    id || '', { enabled: activeTab === 'extensions' && !!id }
  );
  const { data: allExtPacks } = useExtensionPacks(
    { limit: 100, enabled: activeTab === 'extensions' }
  );
  const { data: tlsProfilesData } = useTLSProfiles(
    { limit: 100, enabled: activeTab === 'network' }
  );
  const { data: dnsResolversData } = useDNSResolvers(
    { limit: 100, enabled: activeTab === 'network' }
  );

  // Mutations
  const importCookies = useImportCookies();
  const exportCookies = useExportCookies();
  const testFingerprint = useTestFingerprint();
  const createBookmark = useCreateBookmark();
  const deleteBookmark = useDeleteBookmark();
  const deleteAllBookmarks = useDeleteAllBookmarks();
  const attachExtPack = useAttachExtensionPack();
  const detachExtPack = useDetachExtensionPack();
  const exportSession = useExportSession();
  const restoreSession = useRestoreSession();

  // Dialog states
  const [addBookmarkOpen, setAddBookmarkOpen] = useState(false);
  const [newBookmarkTitle, setNewBookmarkTitle] = useState('');
  const [newBookmarkUrl, setNewBookmarkUrl] = useState('');
  const [newBookmarkFolderId, setNewBookmarkFolderId] = useState('');
  const [exportSessionOpen, setExportSessionOpen] = useState(false);
  const [restoreSessionOpen, setRestoreSessionOpen] = useState(false);
  const [restorePath, setRestorePath] = useState('');
  const [includeUserDataDir, setIncludeUserDataDir] = useState(false);
  const [sessionMessage, setSessionMessage] = useState('');
  const cookieFileRef = useRef<HTMLInputElement>(null);

  // Fingerprint test state
  const [fingerprintTestResult, setFingerprintTestResult] = useState<FingerprintTestResponse | null>(null);
  const [testUrl, setTestUrl] = useState('https://browserleaks.com/javascript');

  // Comprehensive multi-platform test state
  const [comprehensiveTestResult, setComprehensiveTestResult] = useState<ComprehensiveTestResponse | null>(null);
  const [showTestHistory, setShowTestHistory] = useState(false);
  const [selectedTestIds, setSelectedTestIds] = useState<string[]>([]);
  const comprehensiveTest = useComprehensiveTest();
  const rebuildMatrix = useRebuildComprehensiveTestMatrix();
  const { data: testHistory, refetch: refetchTestHistory } = useFingerprintTests(id || '', { limit: 50 });

  // ===== Basic Form State =====
  const [name, setName] = useState('');
  const [groupName, setGroupName] = useState('');
  const [tags, setTags] = useState('');
  const [antiDetectionPolicyId, setAntiDetectionPolicyId] = useState<string | null>(null);
  const [hasChanges, setHasChanges] = useState(false);
  const [advancedConfig, setAdvancedConfig] = useState<AdvancedFeaturesConfig>({});

  // ===== Browser Identity Settings =====
  const [operatingSystem, setOperatingSystem] = useState('win10');
  const [userAgent, setUserAgent] = useState('');
  const [platform, setPlatform] = useState('Win32');

  // ===== Screen & Viewport =====
  const [screenWidth, setScreenWidth] = useState('1920');
  const [screenHeight, setScreenHeight] = useState('1080');
  const [devicePixelRatio, setDevicePixelRatio] = useState('1');

  // ===== Navigator Settings =====
  const [hardwareConcurrency, setHardwareConcurrency] = useState(8);
  const [deviceMemory, setDeviceMemory] = useState(8);
  const [doNotTrack, setDoNotTrack] = useState(false);
  const [locale, setLocale] = useState('en-US');
  const [languages, setLanguages] = useState('en-US,en');
  const [fillLanguageBasedOnIp, setFillLanguageBasedOnIp] = useState(false);

  // ===== Time & Geo =====
  const [timezoneId, setTimezoneId] = useState('');
  const [fillTimezoneBasedOnIp, setFillTimezoneBasedOnIp] = useState(false);
  const [geolocationEnabled, setGeolocationEnabled] = useState(false);
  const [geolocationBehaviour, setGeolocationBehaviour] = useState<'prompt' | 'allow' | 'block'>('prompt');
  const [fillGeolocationBasedOnIp, setFillGeolocationBasedOnIp] = useState(false);
  const [geoLatitude, setGeoLatitude] = useState('');
  const [geoLongitude, setGeoLongitude] = useState('');
  const [geoAccuracy, setGeoAccuracy] = useState('100');

  // ===== WebRTC =====
  const [webrtcMode, setWebrtcMode] = useState('basic_alter');
  const [webrtcPublicIp, setWebrtcPublicIp] = useState('');
  const [webrtcLocalIp, setWebrtcLocalIp] = useState('');

  // ===== WebGL =====
  const [webglEnabled, setWebglEnabled] = useState(true);
  const [webglVendor, setWebglVendor] = useState('Google Inc. (NVIDIA)');
  const [webglRenderer, setWebglRenderer] = useState('');
  const [webglUnmaskedVendor, setWebglUnmaskedVendor] = useState('NVIDIA Corporation');
  const [webglUnmaskedRenderer, setWebglUnmaskedRenderer] = useState('');
  const [webglNoiseEnabled, setWebglNoiseEnabled] = useState(true);
  const [webglNoiseIntensity, setWebglNoiseIntensity] = useState(0.0001);

  // ===== Canvas =====
  const [canvasMode, setCanvasMode] = useState<'noise' | 'off' | 'block'>('noise');

  // ===== Audio =====
  const [audioContextMode, setAudioContextMode] = useState<'noise' | 'off'>('noise');

  // ===== WebGL Image & Metadata =====
  const [webglImageMode, setWebglImageMode] = useState<'noise' | 'off'>('noise');
  const [webglMetadataMode, setWebglMetadataMode] = useState<'noise' | 'off'>('noise');

  // ===== Fonts =====
  const [fontMaskingEnabled, setFontMaskingEnabled] = useState(true);
  const [unicodeGlyphsProtection, setUnicodeGlyphsProtection] = useState(true);
  const [fontCount, setFontCount] = useState(50);

  // ===== Media Devices =====
  const [maskMediaDevices, setMaskMediaDevices] = useState(true);
  const [mediaMicrophones, setMediaMicrophones] = useState(1);
  const [mediaCameras, setMediaCameras] = useState(1);
  const [mediaSpeakers, setMediaSpeakers] = useState(1);

  // ===== ClientRects =====
  const [clientRectsEnabled, setClientRectsEnabled] = useState(true);
  const [clientRectsNoise, setClientRectsNoise] = useState(0.1);

  // ===== Browser Features =====
  const [allowWebcamAccess, setAllowWebcamAccess] = useState(true);
  const [activeSessionLock, setActiveSessionLock] = useState(false);
  const [showProfileNameInBrowser, setShowProfileNameInBrowser] = useState(true);

  // ===== Proxy =====
  const [proxyServer, setProxyServer] = useState('');
  const [proxyUsername, setProxyUsername] = useState('');
  const [proxyPassword, setProxyPassword] = useState('');

  // ===== Fingerprint Seed =====
  const [fingerprintSeed, setFingerprintSeed] = useState('');

  // UI State - reserved for future collapsible sections (currently unused)
  // const [webglSectionOpen, setWebglSectionOpen] = useState(false);
  // const [navigatorSectionOpen, setNavigatorSectionOpen] = useState(false);
  // const [hardwareSectionOpen, setHardwareSectionOpen] = useState(false);

  // Build current config for validation (memoized to prevent excessive re-renders)
  const currentConfig = useMemo(() => ({
    // Browser identity
    operating_system: operatingSystem,
    userAgent: userAgent || undefined,
    user_agent: userAgent || undefined,
    locale,
    timezone_id: timezoneId || undefined,
    fingerprint_seed: fingerprintSeed || undefined,

    // Platform
    platform,

    // Viewport/Screen
    viewport: {
      width: parseInt(screenWidth) || 1920,
      height: parseInt(screenHeight) || 1080,
      devicePixelRatio: parseFloat(devicePixelRatio) || 1,
    },

    // Navigator
    navigator: {
      platform,
      hardware_concurrency: hardwareConcurrency,
      device_memory: deviceMemory,
      do_not_track: doNotTrack,
      languages: languages.split(',').map(l => l.trim()).filter(Boolean),
    },

    // WebGL
    webgl: {
      enabled: webglEnabled,
      vendor: webglVendor,
      renderer: webglRenderer,
      unmasked_vendor: webglUnmaskedVendor,
      unmasked_renderer: webglUnmaskedRenderer,
    },

    // Canvas
    canvas: {
      mode: canvasMode,
      enabled: canvasMode !== 'off',
    },

    // Audio
    audio: {
      mode: audioContextMode,
      enabled: audioContextMode !== 'off',
    },
  }), [
    operatingSystem, userAgent, locale, timezoneId, fingerprintSeed,
    platform, screenWidth, screenHeight, devicePixelRatio,
    hardwareConcurrency, deviceMemory, doNotTrack, languages,
    webglEnabled, webglVendor, webglRenderer, webglUnmaskedVendor, webglUnmaskedRenderer,
    canvasMode, audioContextMode,
  ]);

  // Initialize form with profile data
  useEffect(() => {
    if (profile) {
      setName(profile.name);
      setGroupName(profile.group_name || '');
      setTags(profile.tags?.join(', ') || '');
      setAntiDetectionPolicyId(profile.anti_detection_policy_id);

      const config = profile.config || {};

      // Basic browser settings
      setUserAgent((config.user_agent as string) || '');
      setLocale((config.locale as string) || 'en-US');
      setTimezoneId((config.timezone_id as string) || '');
      setOperatingSystem((config.operating_system as string) || 'win10');

      // Viewport/Screen
      if (config.viewport) {
        const viewport = config.viewport as { width?: number; height?: number; devicePixelRatio?: number };
        setScreenWidth(viewport.width?.toString() || '1920');
        setScreenHeight(viewport.height?.toString() || '1080');
        setDevicePixelRatio(viewport.devicePixelRatio?.toString() || '1');
      }

      // Navigator
      const nav = config.navigator as Record<string, unknown> || {};
      setPlatform((nav.platform as string) || 'Win32');
      setHardwareConcurrency((nav.hardware_concurrency as number) || 8);
      setDeviceMemory((nav.device_memory as number) || 8);
      setDoNotTrack((nav.do_not_track as boolean) || false);
      setLanguages((nav.languages as string[])?.join(',') || 'en-US,en');
      setFillLanguageBasedOnIp((nav.fill_language_based_on_ip as boolean) || false);

      // Geolocation
      const geo = config.geolocation as Record<string, unknown> || {};
      setGeolocationEnabled((geo.enabled as boolean) || false);
      setGeolocationBehaviour((geo.behaviour as 'prompt' | 'allow' | 'block') || 'prompt');
      setFillGeolocationBasedOnIp((geo.fill_based_on_ip as boolean) || false);
      setGeoLatitude((geo.latitude as number)?.toString() || '');
      setGeoLongitude((geo.longitude as number)?.toString() || '');
      setGeoAccuracy((geo.accuracy as number)?.toString() || '100');

      // Timezone
      setFillTimezoneBasedOnIp((config.fill_timezone_based_on_ip as boolean) || false);

      // WebRTC
      const webrtc = config.webrtc as Record<string, unknown> || {};
      setWebrtcMode((webrtc.mode as string) || 'basic_alter');
      setWebrtcPublicIp((webrtc.public_ip as string) || '');
      setWebrtcLocalIp((webrtc.local_ip as string) || '');

      // WebGL
      const webgl = config.webgl as Record<string, unknown> || {};
      setWebglEnabled((webgl.enabled as boolean) !== false);
      setWebglVendor((webgl.vendor as string) || 'Google Inc. (NVIDIA)');
      setWebglRenderer((webgl.renderer as string) || '');
      setWebglUnmaskedVendor((webgl.unmasked_vendor as string) || 'NVIDIA Corporation');
      setWebglUnmaskedRenderer((webgl.unmasked_renderer as string) || '');
      setWebglNoiseEnabled((webgl.shader_noise as boolean) !== false);
      setWebglNoiseIntensity((webgl.noise_intensity as number) || 0.0001);

      // Canvas
      const canvas = config.canvas as Record<string, unknown> || {};
      setCanvasMode((canvas.mode as 'noise' | 'off' | 'block') || 'noise');

      // Audio
      const audio = config.audio as Record<string, unknown> || {};
      setAudioContextMode((audio.mode as 'noise' | 'off') || 'noise');

      // WebGL Image & Metadata
      const webglImage = config.webgl_image as Record<string, unknown> || {};
      setWebglImageMode((webglImage.mode as 'noise' | 'off') || 'noise');
      const webglMeta = config.webgl_metadata as Record<string, unknown> || {};
      setWebglMetadataMode((webglMeta.mode as 'noise' | 'off') || 'noise');

      // Fonts
      const fonts = config.fonts as Record<string, unknown> || {};
      setFontMaskingEnabled((fonts.masking_enabled as boolean) !== false);
      setUnicodeGlyphsProtection((fonts.unicode_glyphs_protection as boolean) !== false);
      setFontCount((fonts.font_count as number) || 50);

      // Media devices
      const media = config.media as Record<string, unknown> || {};
      setMaskMediaDevices((media.mask_devices as boolean) !== false);
      setMediaMicrophones((media.microphones as number) ?? 1);
      setMediaCameras((media.cameras as number) ?? 1);
      setMediaSpeakers((media.speakers as number) ?? 1);

      // ClientRects
      const rects = config.clientrects as Record<string, unknown> || {};
      setClientRectsEnabled((rects.enabled as boolean) !== false);
      setClientRectsNoise((rects.noise_level as number) || 0.1);

      // Browser Features
      const browserFeatures = config.browser_features as Record<string, unknown> || {};
      setAllowWebcamAccess((browserFeatures.allow_webcam_access as boolean) !== false);
      setActiveSessionLock((browserFeatures.active_session_lock as boolean) || false);
      setShowProfileNameInBrowser((browserFeatures.show_profile_name as boolean) !== false);

      // Proxy
      if (config.proxy) {
        const proxy = config.proxy as { server?: string; username?: string; password?: string };
        setProxyServer(proxy.server || '');
        setProxyUsername(proxy.username || '');
        setProxyPassword(proxy.password || '');
      }

      // Seed
      setFingerprintSeed((config.fingerprint_seed as string) || '');

      // Advanced features (prefer config.advanced, fallback to legacy root keys)
      const advancedFromConfig = config.advanced as Record<string, unknown> | undefined;
      const advancedKeys = [
        'automation', 'client_hints', 'webgpu', 'port_scan_protection',
        'battery', 'network_info', 'sensors', 'preferences', 'permissions',
        'speech_synthesis', 'drm', 'privacy_mode', 'display', 'hardware_noise',
        'media_codecs', 'keyboard_layout', 'tls_fingerprint', 'dns', 'cookie_robot',
      ];
      let nextAdvanced: AdvancedFeaturesConfig = {};
      if (advancedFromConfig && typeof advancedFromConfig === 'object') {
        nextAdvanced = advancedFromConfig as AdvancedFeaturesConfig;
      } else {
        const legacyAdvanced: Record<string, unknown> = {};
        advancedKeys.forEach((key) => {
          if (config[key] && typeof config[key] === 'object') {
            legacyAdvanced[key] = config[key];
          }
        });
        nextAdvanced = legacyAdvanced as AdvancedFeaturesConfig;
      }
      setAdvancedConfig(nextAdvanced);
    }
  }, [profile]);

  const handleSave = async () => {
    if (!id) return;

    const config: Record<string, unknown> = {
      // Browser identity
      operating_system: operatingSystem,
      user_agent: userAgent || undefined,
      locale,
      timezone_id: timezoneId || undefined,
      fingerprint_seed: fingerprintSeed || undefined,
      advanced: advancedConfig,

      // Viewport/Screen
      viewport: {
        width: parseInt(screenWidth) || 1920,
        height: parseInt(screenHeight) || 1080,
        devicePixelRatio: parseFloat(devicePixelRatio) || 1,
      },

      // Navigator
      navigator: {
        platform,
        hardware_concurrency: hardwareConcurrency,
        device_memory: deviceMemory,
        do_not_track: doNotTrack,
        languages: languages.split(',').map(l => l.trim()).filter(Boolean),
        fill_language_based_on_ip: fillLanguageBasedOnIp,
      },

      // Timezone
      fill_timezone_based_on_ip: fillTimezoneBasedOnIp,

      // Geolocation
      geolocation: {
        enabled: geolocationEnabled,
        behaviour: geolocationBehaviour,
        fill_based_on_ip: fillGeolocationBasedOnIp,
        latitude: geolocationEnabled ? (parseFloat(geoLatitude) || undefined) : undefined,
        longitude: geolocationEnabled ? (parseFloat(geoLongitude) || undefined) : undefined,
        accuracy: geolocationEnabled ? (parseFloat(geoAccuracy) || 100) : undefined,
      },

      // WebRTC
      webrtc: {
        enabled: webrtcMode !== 'disabled',
        mode: webrtcMode,
        public_ip: webrtcPublicIp || undefined,
        local_ip: webrtcLocalIp || undefined,
      },

      // WebGL
      webgl: {
        enabled: webglEnabled,
        vendor_override: webglEnabled,
        renderer_override: webglEnabled,
        vendor: webglVendor,
        renderer: webglRenderer,
        unmasked_vendor: webglUnmaskedVendor,
        unmasked_renderer: webglUnmaskedRenderer,
        shader_noise: webglNoiseEnabled,
        noise_intensity: webglNoiseIntensity,
      },

      // Canvas
      canvas: {
        mode: canvasMode,
        enabled: canvasMode !== 'off',
      },

      // Audio
      audio: {
        mode: audioContextMode,
        enabled: audioContextMode !== 'off',
      },

      // WebGL Image & Metadata
      webgl_image: {
        mode: webglImageMode,
        enabled: webglImageMode !== 'off',
      },
      webgl_metadata: {
        mode: webglMetadataMode,
        enabled: webglMetadataMode !== 'off',
      },

      // Fonts
      fonts: {
        masking_enabled: fontMaskingEnabled,
        unicode_glyphs_protection: unicodeGlyphsProtection,
        font_count: fontCount,
      },

      // Media devices
      media: {
        mask_devices: maskMediaDevices,
        microphones: mediaMicrophones,
        cameras: mediaCameras,
        speakers: mediaSpeakers,
      },

      // ClientRects
      clientrects: {
        enabled: clientRectsEnabled,
        noise_level: clientRectsNoise,
      },

      // Browser Features
      browser_features: {
        allow_webcam_access: allowWebcamAccess,
        active_session_lock: activeSessionLock,
        show_profile_name: showProfileNameInBrowser,
      },

      // Proxy
      ...(proxyServer && {
        proxy: {
          server: proxyServer,
          ...(proxyUsername && { username: proxyUsername }),
          ...(proxyPassword && { password: proxyPassword }),
        },
      }),
    };

    const data: UpdateProfileData = {
      name,
      group_name: groupName || null,
      tags: tags ? tags.split(',').map((t) => t.trim()).filter(Boolean) : [],
      config,
      anti_detection_policy_id: antiDetectionPolicyId,
    };

    // Check if profile is running - API will reject with 409
    const isRunning = status?.status?.toLowerCase() === 'running';
    if (isRunning) {
      toast({
        title: 'Cannot save while profile is running',
        description: 'Stop the profile before making changes.',
        variant: 'destructive',
      });
      return;
    }

    try {
      await updateProfile.mutateAsync({ profileId: id, data });
      setHasChanges(false);
      toast({
        title: 'Changes saved',
        description: 'Profile settings have been updated.',
      });
      refetch();
    } catch (error: unknown) {
      const err = error as { response?: { status?: number; data?: { detail?: { code?: string; message?: string } } } };

      if (err?.response?.status === 409) {
        const code = err?.response?.data?.detail?.code;
        if (code === 'PROFILE_RUNNING') {
          toast({
            title: 'Profile is running',
            description: 'Stop the profile before making changes.',
            variant: 'destructive',
          });
        } else if (code === 'PROFILE_LOCKED') {
          toast({
            title: 'Profile is locked',
            description: 'Another session is using this profile. Close it first.',
            variant: 'destructive',
          });
        } else {
          toast({
            title: 'Conflict error',
            description: err?.response?.data?.detail?.message || 'Could not update profile.',
            variant: 'destructive',
          });
        }
      } else {
        toast({
          title: 'Failed to save',
          description: 'An unexpected error occurred.',
          variant: 'destructive',
        });
      }
      console.error('Failed to update profile:', error);
    }
  };

  const handleStart = async () => {
    if (!id) return;
    try {
      await startProfile.mutateAsync({ profileId: id });
      toast({
        title: 'Profile starting',
        description: 'The browser is launching...',
      });
    } catch (error: unknown) {
      const err = error as { response?: { status?: number; data?: { detail?: { code?: string; message?: string } } } };
      if (err?.response?.status === 409) {
        const code = err?.response?.data?.detail?.code;
        if (code === 'PROFILE_LOCKED') {
          toast({
            title: 'Profile is locked',
            description: 'Another session is using this profile.',
            variant: 'destructive',
          });
        } else if (code === 'PROFILE_ALREADY_RUNNING') {
          toast({
            title: 'Profile already running',
            description: 'This profile is already active.',
          });
        } else {
          toast({
            title: 'Cannot start profile',
            description: err?.response?.data?.detail?.message || 'Profile may already be running.',
            variant: 'destructive',
          });
        }
        // 409 errors are expected, don't log as error
      } else {
        toast({
          title: 'Failed to start profile',
          description: 'An unexpected error occurred.',
          variant: 'destructive',
        });
        console.error('Failed to start profile:', error);
      }
    }
  };

  const handleStop = async () => {
    if (!id) return;
    try {
      await stopProfile.mutateAsync(id);
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: { code?: string } } } };
      if (err?.response?.data?.detail?.code !== 'PROFILE_NOT_RUNNING') {
        console.error('Failed to stop profile:', error);
      }
    }
  };

  const markChanged = () => {
    if (!hasChanges) setHasChanges(true);
  };

  // Randomize fingerprint
  const handleRandomizeFingerprint = () => {
    const seed = generateRandomSeed();
    setFingerprintSeed(seed);

    const fp = generateFingerprintFromSeed(seed);

    setOperatingSystem(fp.os);
    setPlatform(fp.platform);
    setHardwareConcurrency(fp.hardwareConcurrency);
    setDeviceMemory(fp.deviceMemory);
    setScreenWidth(fp.screenResolution.width.toString());
    setScreenHeight(fp.screenResolution.height.toString());
    setDevicePixelRatio(fp.screenResolution.devicePixelRatio.toString());
    setWebglVendor(fp.webglVendor);
    setWebglRenderer(fp.webglRenderer);

    // Find matching user agent
    const osInfo = OPERATING_SYSTEMS.find(o => o.value === fp.os);
    if (osInfo) {
      const matchingUA = USER_AGENTS.find(ua => ua.os === fp.os);
      if (matchingUA) {
        setUserAgent(matchingUA.value);
      }
    }

    markChanged();
  };

  // Cookie handlers
  const handleImportCookies = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !id) return;
    const formData = new FormData();
    formData.append('file', file);
    try {
      const result = await importCookies.mutateAsync({ profileId: id, formData });
      setSessionMessage(`Imported ${result.imported} cookies`);
      toast({
        title: 'Cookies imported',
        description: `Imported ${result.imported} cookies successfully.`,
      });
      refetchCookies();
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: { code?: string; message?: string } } } };
      if (err?.response?.data?.detail?.code === 'PROFILE_NOT_RUNNING') {
        setSessionMessage('Profile must be running to import cookies. Start the profile first.');
        toast({
          title: 'Profile not running',
          description: 'Start the profile first to import cookies.',
          variant: 'destructive',
        });
      } else {
        const message = err?.response?.data?.detail?.message || 'Failed to import cookies';
        setSessionMessage(message);
        toast({
          title: 'Import failed',
          description: message,
          variant: 'destructive',
        });
      }
      console.error('Failed to import cookies:', error);
    }
  };

  const handleExportCookies = async () => {
    if (!id) return;
    try {
      const result = await exportCookies.mutateAsync({ profileId: id, format: 'json' });
      setSessionMessage(`Cookies exported to: ${result.export_path}`);
      toast({
        title: 'Cookies exported',
        description: `Exported to: ${result.export_path}`,
      });
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: { code?: string; message?: string } } } };
      if (err?.response?.data?.detail?.code === 'PROFILE_NOT_RUNNING') {
        setSessionMessage('Profile must be running to export cookies. Start the profile first.');
        toast({
          title: 'Profile not running',
          description: 'Start the profile first to export cookies.',
          variant: 'destructive',
        });
      } else {
        const message = err?.response?.data?.detail?.message || 'Failed to export cookies';
        setSessionMessage(message);
        toast({
          title: 'Export failed',
          description: message,
          variant: 'destructive',
        });
      }
      console.error('Failed to export cookies:', error);
    }
  };

  // Bookmark handlers
  const handleAddBookmark = async () => {
    if (!id || !newBookmarkTitle || !newBookmarkUrl) return;
    try {
      await createBookmark.mutateAsync({
        profileId: id,
        data: {
          title: newBookmarkTitle,
          url: newBookmarkUrl,
          folder: newBookmarkFolderId || undefined,
        },
      });
      setAddBookmarkOpen(false);
      setNewBookmarkTitle('');
      setNewBookmarkUrl('');
      setNewBookmarkFolderId('');
      refetchBookmarks();
    } catch (error) {
      console.error('Failed to add bookmark:', error);
    }
  };

  const handleDeleteBookmark = async (bookmarkId: string) => {
    if (!id) return;
    try {
      await deleteBookmark.mutateAsync({ profileId: id, bookmarkId });
      refetchBookmarks();
    } catch (error) {
      console.error('Failed to delete bookmark:', error);
    }
  };

  const handleClearAllBookmarks = async () => {
    if (!id) return;
    try {
      await deleteAllBookmarks.mutateAsync({ profileId: id });
      refetchBookmarks();
    } catch (error) {
      console.error('Failed to clear bookmarks:', error);
    }
  };

  // Extension pack handlers
  const handleAttachExtPack = async (packId: string) => {
    if (!id) return;
    try {
      await attachExtPack.mutateAsync({ profileId: id, packId });
      refetchProfileExtPacks();
    } catch (error) {
      console.error('Failed to attach extension pack:', error);
    }
  };

  const handleDetachExtPack = async (packId: string) => {
    if (!id) return;
    try {
      await detachExtPack.mutateAsync({ profileId: id, packId });
      refetchProfileExtPacks();
    } catch (error) {
      console.error('Failed to detach extension pack:', error);
    }
  };

  // Session handlers
  const handleExportSession = async () => {
    if (!id) return;
    try {
      const result = await exportSession.mutateAsync({
        profile_id: id,
        include_user_data_dir: includeUserDataDir,
      });
      setSessionMessage(`Session exported to: ${result.export_path}`);
      toast({
        title: 'Session exported',
        description: `Exported to: ${result.export_path}`,
      });
      setExportSessionOpen(false);
    } catch (error: unknown) {
      console.error('Failed to export session:', error);
      const err = error as { response?: { data?: { detail?: { code?: string; message?: string } } } };
      if (err?.response?.data?.detail?.code === 'PROFILE_NOT_RUNNING') {
        setSessionMessage('Profile must be running to export session. Start the profile first.');
        toast({
          title: 'Profile not running',
          description: 'Start the profile first to export session.',
          variant: 'destructive',
        });
      } else {
        const message = err?.response?.data?.detail?.message || 'Failed to export session';
        setSessionMessage(message);
        toast({
          title: 'Export failed',
          description: message,
          variant: 'destructive',
        });
      }
    }
  };

  const handleRestoreSession = async () => {
    if (!id || !restorePath) return;
    try {
      const result = await restoreSession.mutateAsync({
        profile_id: id,
        export_path: restorePath,
      });
      setSessionMessage(result.message || 'Session restored successfully');
      toast({
        title: 'Session restored',
        description: result.message || 'Session restored successfully.',
      });
      setRestoreSessionOpen(false);
      setRestorePath('');
    } catch (error: unknown) {
      console.error('Failed to restore session:', error);
      const err = error as { response?: { data?: { detail?: { message?: string } } } };
      const message = err?.response?.data?.detail?.message || 'Failed to restore session';
      setSessionMessage(message);
      toast({
        title: 'Restore failed',
        description: message,
        variant: 'destructive',
      });
    }
  };


  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="h-6 w-6 animate-spin" />
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="text-center py-12">
        <h2 className="text-lg font-semibold">Profile not found</h2>
        <p className="text-muted-foreground mt-2">
          The profile you're looking for doesn't exist.
        </p>
        <Button className="mt-4" onClick={() => navigate('/profiles')}>
          Back to Profiles
        </Button>
      </div>
    );
  }

  const isRunning = status?.status === 'running';
  const availableRenderers = WEBGL_RENDERERS[webglVendor] || [];
  const availableUnmaskedRenderers = WEBGL_UNMASKED_RENDERERS[webglUnmaskedVendor] || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" onClick={() => navigate('/profiles')}>
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <h2 className="text-2xl font-bold">{profile.name}</h2>
            <p className="text-sm text-muted-foreground">
              ID: {profile.id}
            </p>
          </div>
          <Badge variant={isRunning ? 'success' : 'secondary'}>
            {isRunning ? 'Running' : 'Stopped'}
          </Badge>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={handleRandomizeFingerprint}>
            <Shuffle className="mr-2 h-4 w-4" />
            Randomize
          </Button>
          {isRunning ? (
            <Button variant="outline" onClick={handleStop} disabled={stopProfile.isPending}>
              <Square className="mr-2 h-4 w-4" />
              Stop
            </Button>
          ) : (
            <Button variant="outline" onClick={handleStart} disabled={startProfile.isPending}>
              <Play className="mr-2 h-4 w-4" />
              Start
            </Button>
          )}
          <Button
            onClick={handleSave}
            disabled={!hasChanges || updateProfile.isPending || isRunning}
            title={isRunning ? 'Stop the profile to save changes' : undefined}
          >
            <Save className="mr-2 h-4 w-4" />
            {updateProfile.isPending ? 'Saving...' : isRunning ? 'Stop to Save' : 'Save Changes'}
          </Button>
        </div>
      </div>

      {/* Session Message */}
      {sessionMessage && (
        <Card className="border-green-500">
          <CardContent className="py-3 flex items-center justify-between">
            <span>{sessionMessage}</span>
            <Button variant="ghost" size="sm" onClick={() => setSessionMessage('')}>
              Dismiss
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Tabs */}
      <Tabs defaultValue="general" value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="flex-wrap h-auto">
          <TabsTrigger value="general">General</TabsTrigger>
          <TabsTrigger value="profile-features">
            <Fingerprint className="h-4 w-4 mr-1" />
            Profile Features
          </TabsTrigger>
          <TabsTrigger value="advanced-features">
            <Settings2 className="h-4 w-4 mr-1" />
            Advanced Features
          </TabsTrigger>
          <TabsTrigger value="profile-data">
            <Globe className="h-4 w-4 mr-1" />
            Profile Data Directory
          </TabsTrigger>
          <TabsTrigger value="extensions">
            <Puzzle className="h-4 w-4 mr-1" />
            Extensions
          </TabsTrigger>
          <TabsTrigger value="network">
            <Network className="h-4 w-4 mr-1" />
            Network
          </TabsTrigger>
          <TabsTrigger value="settings-test">
            <FlaskConical className="h-4 w-4 mr-1" />
            Settings & Test
          </TabsTrigger>
        </TabsList>

        {/* ===== PROFILE FEATURES TAB (formerly Fingerprint) ===== */}
        <TabsContent value="profile-features" className="space-y-4">
          {/* Real-Time Config Validation */}
          <ConfigValidation
            config={currentConfig}
            debounceMs={500}
            showScore={true}
            autoValidate={true}
          />

          {/* OS & Browser */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Monitor className="h-5 w-5" />
                Operating System & Browser
              </CardTitle>
              <CardDescription>Base fingerprint configuration</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="grid gap-2">
                  <Label htmlFor="os">Operating System</Label>
                  <Select value={operatingSystem} onValueChange={(v) => { setOperatingSystem(v); markChanged(); }}>
                    <SelectTrigger id="os">
                      <SelectValue placeholder="Select OS" />
                    </SelectTrigger>
                    <SelectContent>
                      {OPERATING_SYSTEMS.map((os) => (
                        <SelectItem key={os.value} value={os.value}>{os.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="platform">Platform (navigator.platform)</Label>
                  <Select value={platform} onValueChange={(v) => { setPlatform(v); markChanged(); }}>
                    <SelectTrigger id="platform">
                      <SelectValue placeholder="Select platform" />
                    </SelectTrigger>
                    <SelectContent>
                      {PLATFORMS.map((p, index) => (
                        <SelectItem key={`${p.value}-${index}`} value={p.value}>{p.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="grid gap-2">
                <Label>User Agent</Label>
                <Select
                  value={USER_AGENTS.find(ua => ua.value === userAgent)?.value || 'custom'}
                  onValueChange={(v) => { if (v !== 'custom') { setUserAgent(v); markChanged(); } }}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select a user agent preset" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="custom">Custom</SelectItem>
                    {USER_AGENTS.map((ua) => (
                      <SelectItem key={ua.label} value={ua.value}>{ua.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Textarea
                  value={userAgent}
                  onChange={(e) => { setUserAgent(e.target.value); markChanged(); }}
                  placeholder="Custom user agent string"
                  rows={2}
                  className="font-mono text-xs"
                />
              </div>

              {fingerprintSeed && (
                <div className="p-3 bg-muted rounded-lg">
                  <Label className="text-xs text-muted-foreground">Fingerprint Seed</Label>
                  <code className="block text-xs font-mono mt-1">{fingerprintSeed}</code>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Screen Resolution */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Monitor className="h-5 w-5" />
                Screen Resolution
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-2">
                <Label>Resolution Preset</Label>
                <Select
                  value={SCREEN_RESOLUTIONS.find(r => r.width.toString() === screenWidth && r.height.toString() === screenHeight)?.label || 'custom'}
                  onValueChange={(label) => {
                    const res = SCREEN_RESOLUTIONS.find(r => r.label === label);
                    if (res) {
                      setScreenWidth(res.width.toString());
                      setScreenHeight(res.height.toString());
                      setDevicePixelRatio(res.devicePixelRatio.toString());
                      markChanged();
                    }
                  }}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select resolution" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="custom">Custom</SelectItem>
                    {SCREEN_RESOLUTIONS.map((r) => (
                      <SelectItem key={r.label} value={r.label}>{r.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="grid grid-cols-3 gap-4">
                <div className="grid gap-2">
                  <Label htmlFor="screenWidth">Width</Label>
                  <Input
                    id="screenWidth"
                    type="number"
                    value={screenWidth}
                    onChange={(e) => { setScreenWidth(e.target.value); markChanged(); }}
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="screenHeight">Height</Label>
                  <Input
                    id="screenHeight"
                    type="number"
                    value={screenHeight}
                    onChange={(e) => { setScreenHeight(e.target.value); markChanged(); }}
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="dpr">Device Pixel Ratio</Label>
                  <Input
                    id="dpr"
                    type="number"
                    step="0.25"
                    value={devicePixelRatio}
                    onChange={(e) => { setDevicePixelRatio(e.target.value); markChanged(); }}
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Navigator Settings */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Cpu className="h-5 w-5" />
                Navigator & Hardware
              </CardTitle>
              <CardDescription>Hardware concurrency, device memory, and navigator settings</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="grid gap-2">
                  <Label htmlFor="hwConcurrency">Hardware Concurrency (CPU Cores)</Label>
                  <Select value={hardwareConcurrency.toString()} onValueChange={(v) => { setHardwareConcurrency(parseInt(v)); markChanged(); }}>
                    <SelectTrigger id="hwConcurrency">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {HARDWARE_CONCURRENCY_OPTIONS.map((opt) => (
                        <SelectItem key={opt.value} value={opt.value.toString()}>{opt.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="devMemory">Device Memory (RAM)</Label>
                  <Select value={deviceMemory.toString()} onValueChange={(v) => { setDeviceMemory(parseInt(v)); markChanged(); }}>
                    <SelectTrigger id="devMemory">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {DEVICE_MEMORY_OPTIONS.map((opt) => (
                        <SelectItem key={opt.value} value={opt.value.toString()}>{opt.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="grid gap-2">
                  <Label htmlFor="fpLocale">Language / Locale</Label>
                  <Select value={locale} onValueChange={(v) => {
                    setLocale(v);
                    // Auto-update languages when locale changes
                    const baseLang = v.split('-')[0];
                    setLanguages(`${v},${baseLang}`);
                    markChanged();
                  }}>
                    <SelectTrigger id="fpLocale">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {LOCALES.map((l) => (
                        <SelectItem key={l.value} value={l.value}>{l.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="languages">Languages (comma-separated)</Label>
                  <Input
                    id="languages"
                    value={languages}
                    onChange={(e) => { setLanguages(e.target.value); markChanged(); }}
                    placeholder="en-US,en"
                  />
                </div>
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>Fill Language Based on IP</Label>
                  <p className="text-xs text-muted-foreground">Automatically set language from proxy location</p>
                </div>
                <Switch
                  checked={fillLanguageBasedOnIp}
                  onCheckedChange={(v) => { setFillLanguageBasedOnIp(v); markChanged(); }}
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>Do Not Track</Label>
                  <p className="text-xs text-muted-foreground">Enable DNT header (disabled is more common)</p>
                </div>
                <Switch
                  checked={doNotTrack}
                  onCheckedChange={(v) => { setDoNotTrack(v); markChanged(); }}
                />
              </div>
            </CardContent>
          </Card>

          {/* Time & Geolocation */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Globe className="h-5 w-5" />
                Time & Geolocation
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Timezone Section */}
              <div className="grid gap-2">
                <Label htmlFor="fpTimezone">Timezone</Label>
                <Select value={timezoneId || 'auto'} onValueChange={(v) => { setTimezoneId(v === 'auto' ? '' : v); markChanged(); }}>
                  <SelectTrigger id="fpTimezone">
                    <SelectValue placeholder="Auto (based on proxy)" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="auto">Auto (based on proxy)</SelectItem>
                    {TIMEZONES.map((tz) => (
                      <SelectItem key={tz.value} value={tz.value}>{tz.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>Fill Timezone Based on IP</Label>
                  <p className="text-xs text-muted-foreground">Automatically set timezone from proxy location</p>
                </div>
                <Switch
                  checked={fillTimezoneBasedOnIp}
                  onCheckedChange={(v) => { setFillTimezoneBasedOnIp(v); markChanged(); }}
                />
              </div>

              <Separator />

              {/* Geolocation Section */}
              <div className="grid grid-cols-2 gap-4">
                <div className="grid gap-2">
                  <Label htmlFor="geoBehaviour">Geolocation Behaviour</Label>
                  <Select value={geolocationBehaviour} onValueChange={(v) => { setGeolocationBehaviour(v as 'prompt' | 'allow' | 'block'); markChanged(); }}>
                    <SelectTrigger id="geoBehaviour">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="prompt">Prompt (Ask permission)</SelectItem>
                      <SelectItem value="allow">Allow (Auto-grant)</SelectItem>
                      <SelectItem value="block">Block (Deny all)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="flex items-center justify-between pt-6">
                  <div>
                    <Label>Fill Geolocation Based on IP</Label>
                  </div>
                  <Switch
                    checked={fillGeolocationBasedOnIp}
                    onCheckedChange={(v) => { setFillGeolocationBasedOnIp(v); markChanged(); }}
                  />
                </div>
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>Custom Geolocation Coordinates</Label>
                  <p className="text-xs text-muted-foreground">Override geolocation with specific coordinates</p>
                </div>
                <Switch
                  checked={geolocationEnabled}
                  onCheckedChange={(v) => { setGeolocationEnabled(v); markChanged(); }}
                />
              </div>

              {geolocationEnabled && (
                <div className="grid grid-cols-3 gap-4">
                  <div className="grid gap-2">
                    <Label htmlFor="geoLat">Latitude</Label>
                    <Input
                      id="geoLat"
                      type="number"
                      step="0.0001"
                      value={geoLatitude}
                      onChange={(e) => { setGeoLatitude(e.target.value); markChanged(); }}
                      placeholder="40.7128"
                    />
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="geoLng">Longitude</Label>
                    <Input
                      id="geoLng"
                      type="number"
                      step="0.0001"
                      value={geoLongitude}
                      onChange={(e) => { setGeoLongitude(e.target.value); markChanged(); }}
                      placeholder="-74.0060"
                    />
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="geoAcc">Accuracy (meters)</Label>
                    <Input
                      id="geoAcc"
                      type="number"
                      value={geoAccuracy}
                      onChange={(e) => { setGeoAccuracy(e.target.value); markChanged(); }}
                      placeholder="100"
                    />
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* WebRTC */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Video className="h-5 w-5" />
                WebRTC Control
              </CardTitle>
              <CardDescription>Prevent IP leaks through WebRTC</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-2">
                <Label htmlFor="webrtcMode">WebRTC Mode</Label>
                <Select value={webrtcMode} onValueChange={(v) => { setWebrtcMode(v); markChanged(); }}>
                  <SelectTrigger id="webrtcMode">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {WEBRTC_MODES.map((mode) => (
                      <SelectItem key={mode.value} value={mode.value}>
                        <div>
                          <span>{mode.label}</span>
                          <p className="text-xs text-muted-foreground">{mode.description}</p>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {webrtcMode !== 'disabled' && webrtcMode !== 'real' && (
                <div className="grid grid-cols-2 gap-4">
                  <div className="grid gap-2">
                    <Label htmlFor="webrtcPubIp">Public IP Override</Label>
                    <Input
                      id="webrtcPubIp"
                      value={webrtcPublicIp}
                      onChange={(e) => { setWebrtcPublicIp(e.target.value); markChanged(); }}
                      placeholder="Leave empty to use proxy IP"
                    />
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="webrtcLocIp">Local IP Override</Label>
                    <Input
                      id="webrtcLocIp"
                      value={webrtcLocalIp}
                      onChange={(e) => { setWebrtcLocalIp(e.target.value); markChanged(); }}
                      placeholder="e.g., 192.168.1.100"
                    />
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* WebGL */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Settings2 className="h-5 w-5" />
                    WebGL Fingerprint
                  </CardTitle>
                  <CardDescription>Graphics card fingerprint masking</CardDescription>
                </div>
                <Switch
                  checked={webglEnabled}
                  onCheckedChange={(v) => { setWebglEnabled(v); markChanged(); }}
                />
              </div>
            </CardHeader>
            {webglEnabled && (
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="grid gap-2">
                    <Label htmlFor="webglVendor">WebGL Vendor</Label>
                    <Select value={webglVendor} onValueChange={(v) => { setWebglVendor(v); setWebglRenderer(''); markChanged(); }}>
                      <SelectTrigger id="webglVendor">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {WEBGL_VENDORS.map((v) => (
                          <SelectItem key={v.value} value={v.value}>{v.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="webglRenderer">WebGL Renderer</Label>
                    <Select value={webglRenderer} onValueChange={(v) => { setWebglRenderer(v); markChanged(); }}>
                      <SelectTrigger id="webglRenderer">
                        <SelectValue placeholder="Select renderer" />
                      </SelectTrigger>
                      <SelectContent>
                        {availableRenderers.map((r) => (
                          <SelectItem key={r.value} value={r.value}>{r.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <Separator />

                <div className="grid grid-cols-2 gap-4">
                  <div className="grid gap-2">
                    <Label htmlFor="webglUnmaskedVendor">Unmasked Vendor</Label>
                    <Select value={webglUnmaskedVendor} onValueChange={(v) => { setWebglUnmaskedVendor(v); setWebglUnmaskedRenderer(''); markChanged(); }}>
                      <SelectTrigger id="webglUnmaskedVendor">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {WEBGL_UNMASKED_VENDORS.map((v) => (
                          <SelectItem key={v.value} value={v.value}>{v.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="webglUnmaskedRenderer">Unmasked Renderer</Label>
                    <Select value={webglUnmaskedRenderer} onValueChange={(v) => { setWebglUnmaskedRenderer(v); markChanged(); }}>
                      <SelectTrigger id="webglUnmaskedRenderer">
                        <SelectValue placeholder="Select renderer" />
                      </SelectTrigger>
                      <SelectContent>
                        {availableUnmaskedRenderers.map((r) => (
                          <SelectItem key={r.value} value={r.value}>{r.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div className="flex items-center justify-between">
                  <div>
                    <Label>Shader Noise</Label>
                    <p className="text-xs text-muted-foreground">Add noise to WebGL shader precision</p>
                  </div>
                  <Switch
                    checked={webglNoiseEnabled}
                    onCheckedChange={(v) => { setWebglNoiseEnabled(v); markChanged(); }}
                  />
                </div>

                {webglNoiseEnabled && (
                  <div className="grid gap-2">
                    <Label>Noise Intensity: {webglNoiseIntensity.toFixed(5)}</Label>
                    <Slider
                      value={[webglNoiseIntensity * 10000]}
                      onValueChange={(v) => { setWebglNoiseIntensity(v[0] / 10000); markChanged(); }}
                      min={0}
                      max={100}
                      step={1}
                    />
                    <p className="text-xs text-muted-foreground">Lower = more subtle, Higher = more variation</p>
                  </div>
                )}
              </CardContent>
            )}
          </Card>

          {/* Canvas, Audio, WebGL Image, WebGL Metadata Protection */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Volume2 className="h-5 w-5" />
                Fingerprint Protection
              </CardTitle>
              <CardDescription>Canvas, Audio, and WebGL fingerprint protection settings</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="grid gap-2">
                  <Label htmlFor="canvasMode">Canvas</Label>
                  <Select value={canvasMode} onValueChange={(v) => { setCanvasMode(v as 'noise' | 'off' | 'block'); markChanged(); }}>
                    <SelectTrigger id="canvasMode">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="noise">Noise (Recommended)</SelectItem>
                      <SelectItem value="off">Off</SelectItem>
                      <SelectItem value="block">Block</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="audioMode">AudioContext</Label>
                  <Select value={audioContextMode} onValueChange={(v) => { setAudioContextMode(v as 'noise' | 'off'); markChanged(); }}>
                    <SelectTrigger id="audioMode">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="noise">Noise (Recommended)</SelectItem>
                      <SelectItem value="off">Off</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="grid gap-2">
                  <Label htmlFor="webglImageMode">WebGL Image</Label>
                  <Select value={webglImageMode} onValueChange={(v) => { setWebglImageMode(v as 'noise' | 'off'); markChanged(); }}>
                    <SelectTrigger id="webglImageMode">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="noise">Noise (Recommended)</SelectItem>
                      <SelectItem value="off">Off</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="webglMetaMode">WebGL Metadata</Label>
                  <Select value={webglMetadataMode} onValueChange={(v) => { setWebglMetadataMode(v as 'noise' | 'off'); markChanged(); }}>
                    <SelectTrigger id="webglMetaMode">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="noise">Noise (Recommended)</SelectItem>
                      <SelectItem value="off">Off</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <p className="text-xs text-muted-foreground">
                Noise mode adds slight variations to prevent fingerprint tracking while maintaining functionality.
              </p>
            </CardContent>
          </Card>

          {/* Fonts */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Type className="h-5 w-5" />
                Font Masking
              </CardTitle>
              <CardDescription>Control font fingerprinting protection</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <Label>Enable Font List Masking</Label>
                  <p className="text-xs text-muted-foreground">Limit detectable fonts to reduce fingerprint uniqueness</p>
                </div>
                <Switch
                  checked={fontMaskingEnabled}
                  onCheckedChange={(v) => { setFontMaskingEnabled(v); markChanged(); }}
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>Unicode Glyphs & DOMRect Protection</Label>
                  <p className="text-xs text-muted-foreground">Protect against Unicode glyph and DOMRect fingerprinting</p>
                </div>
                <Switch
                  checked={unicodeGlyphsProtection}
                  onCheckedChange={(v) => { setUnicodeGlyphsProtection(v); markChanged(); }}
                />
              </div>

              {fontMaskingEnabled && (
                <div className="grid gap-2">
                  <Label htmlFor="fontCount">Number of Visible Fonts</Label>
                  <div className="flex items-center gap-4">
                    <Slider
                      value={[fontCount]}
                      onValueChange={(v) => { setFontCount(v[0]); markChanged(); }}
                      min={10}
                      max={100}
                      step={5}
                      className="flex-1"
                    />
                    <span className="text-sm font-mono w-12">{fontCount}</span>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Controls how many fonts are reported to websites (10-100). Lower = better privacy but may affect display.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Media Devices */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Video className="h-5 w-5" />
                    Media Devices
                  </CardTitle>
                  <CardDescription>Configure virtual media device enumeration</CardDescription>
                </div>
                <Switch
                  checked={maskMediaDevices}
                  onCheckedChange={(v) => { setMaskMediaDevices(v); markChanged(); }}
                />
              </div>
            </CardHeader>
            {maskMediaDevices && (
              <CardContent>
                <div className="grid grid-cols-3 gap-4">
                  <div className="grid gap-2">
                    <Label htmlFor="mediaMics">Microphones</Label>
                    <Select value={mediaMicrophones.toString()} onValueChange={(v) => { setMediaMicrophones(parseInt(v)); markChanged(); }}>
                      <SelectTrigger id="mediaMics">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {[0, 1, 2, 3].map((n) => (
                          <SelectItem key={n} value={n.toString()}>{n}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="mediaCams">Cameras</Label>
                    <Select value={mediaCameras.toString()} onValueChange={(v) => { setMediaCameras(parseInt(v)); markChanged(); }}>
                      <SelectTrigger id="mediaCams">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {[0, 1, 2, 3].map((n) => (
                          <SelectItem key={n} value={n.toString()}>{n}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="mediaSpkrs">Speakers</Label>
                    <Select value={mediaSpeakers.toString()} onValueChange={(v) => { setMediaSpeakers(parseInt(v)); markChanged(); }}>
                      <SelectTrigger id="mediaSpkrs">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {[0, 1, 2, 3].map((n) => (
                          <SelectItem key={n} value={n.toString()}>{n}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <p className="text-xs text-muted-foreground mt-2">
                  Set to 0 to hide all devices. Note: Camera/mic must have devices to use them.
                </p>
              </CardContent>
            )}
          </Card>

          {/* ClientRects */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>ClientRects Noise</CardTitle>
                  <CardDescription>Add noise to element dimension measurements</CardDescription>
                </div>
                <Switch
                  checked={clientRectsEnabled}
                  onCheckedChange={(v) => { setClientRectsEnabled(v); markChanged(); }}
                />
              </div>
            </CardHeader>
            {clientRectsEnabled && (
              <CardContent>
                <div className="grid gap-2">
                  <Label>Noise Level: {clientRectsNoise.toFixed(2)}</Label>
                  <Slider
                    value={[clientRectsNoise * 100]}
                    onValueChange={(v) => { setClientRectsNoise(v[0] / 100); markChanged(); }}
                    min={0}
                    max={50}
                    step={1}
                  />
                  <p className="text-xs text-muted-foreground">0.05-0.2 recommended. Higher values may cause layout issues.</p>
                </div>
              </CardContent>
            )}
          </Card>

          {/* Browser Features */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Settings2 className="h-5 w-5" />
                Browser Features
              </CardTitle>
              <CardDescription>Additional browser behavior settings</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <Label>Allow Webcam Access</Label>
                  <p className="text-xs text-muted-foreground">Allow websites to request webcam permission</p>
                </div>
                <Switch
                  checked={allowWebcamAccess}
                  onCheckedChange={(v) => { setAllowWebcamAccess(v); markChanged(); }}
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>Active Session Lock</Label>
                  <p className="text-xs text-muted-foreground">Prevent multiple browser instances from using this profile</p>
                </div>
                <Switch
                  checked={activeSessionLock}
                  onCheckedChange={(v) => { setActiveSessionLock(v); markChanged(); }}
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>Show Profile Name in Browser</Label>
                  <p className="text-xs text-muted-foreground">Display profile name in browser window title</p>
                </div>
                <Switch
                  checked={showProfileNameInBrowser}
                  onCheckedChange={(v) => { setShowProfileNameInBrowser(v); markChanged(); }}
                />
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ===== GENERAL TAB ===== */}
        <TabsContent value="general" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Profile Information</CardTitle>
              <CardDescription>Basic profile settings</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-2">
                <Label htmlFor="name">Profile Name</Label>
                <Input
                  id="name"
                  value={name}
                  onChange={(e) => { setName(e.target.value); markChanged(); }}
                  placeholder="Enter profile name"
                />
              </div>

              <div className="grid gap-2">
                <Label htmlFor="group">Group</Label>
                <Input
                  id="group"
                  value={groupName}
                  onChange={(e) => { setGroupName(e.target.value); markChanged(); }}
                  placeholder="Enter group name (optional)"
                />
              </div>

              <div className="grid gap-2">
                <Label htmlFor="tags">Tags (comma-separated)</Label>
                <Input
                  id="tags"
                  value={tags}
                  onChange={(e) => { setTags(e.target.value); markChanged(); }}
                  placeholder="tag1, tag2, tag3"
                />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Profile Details</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Engine Type</span>
                <span>{profile.engine_type}</span>
              </div>
              <Separator />
              <div className="flex justify-between">
                <span className="text-muted-foreground">User Data Directory</span>
                <span className="truncate max-w-[300px]" title={profile.user_data_dir}>
                  {profile.user_data_dir}
                </span>
              </div>
              <Separator />
              <div className="flex justify-between">
                <span className="text-muted-foreground">Created</span>
                <span>{new Date(profile.created_at * 1000).toLocaleString()}</span>
              </div>
              <Separator />
              <div className="flex justify-between">
                <span className="text-muted-foreground">Last Updated</span>
                <span>{new Date(profile.updated_at * 1000).toLocaleString()}</span>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ===== ADVANCED FEATURES TAB ===== */}
        <TabsContent value="advanced-features" className="space-y-4">
          <AdvancedSettingsPanel
            config={advancedConfig}
            onChange={(next) => {
              setAdvancedConfig(next);
              markChanged();
            }}
          />
        </TabsContent>

        {/* ===== PROFILE DATA DIRECTORY TAB ===== */}
        <TabsContent value="profile-data" className="space-y-4">
          {/* Proxy Section */}
          <Card>
            <CardHeader>
              <CardTitle>Proxy Configuration</CardTitle>
              <CardDescription>Configure proxy settings for this profile</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-2">
                <Label htmlFor="proxyServer">Proxy Server</Label>
                <Input
                  id="proxyServer"
                  value={proxyServer}
                  onChange={(e) => { setProxyServer(e.target.value); markChanged(); }}
                  placeholder="http://proxy.example.com:8080"
                />
                <p className="text-xs text-muted-foreground">
                  Format: protocol://host:port (e.g., http://proxy:8080 or socks5://proxy:1080)
                </p>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="grid gap-2">
                  <Label htmlFor="proxyUsername">Username (optional)</Label>
                  <Input
                    id="proxyUsername"
                    value={proxyUsername}
                    onChange={(e) => { setProxyUsername(e.target.value); markChanged(); }}
                    placeholder="username"
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="proxyPassword">Password (optional)</Label>
                  <Input
                    id="proxyPassword"
                    type="password"
                    value={proxyPassword}
                    onChange={(e) => { setProxyPassword(e.target.value); markChanged(); }}
                    placeholder="password"
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Cookies Section */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Cookies</CardTitle>
                  <CardDescription>
                    {cookiesData?.length || 0} cookies stored
                    <span className="ml-2 text-green-600 dark:text-green-400">(Works on running or stopped browser)</span>
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    ref={cookieFileRef}
                    type="file"
                    accept=".json,.txt"
                    onChange={handleImportCookies}
                    className="hidden"
                  />
                  <Button variant="outline" size="sm" onClick={() => cookieFileRef.current?.click()} disabled={importCookies.isPending}>
                    <Upload className="h-4 w-4 mr-2" />
                    Import
                  </Button>
                  <Button variant="outline" size="sm" onClick={handleExportCookies} disabled={exportCookies.isPending}>
                    <Download className="h-4 w-4 mr-2" />
                    Export
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => refetchCookies()}>
                    <RefreshCw className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {!cookiesData?.length ? (
                <div className="text-center py-8 text-muted-foreground">
                  <Cookie className="h-12 w-12 mx-auto mb-4 opacity-50" />
                  <p>No cookies found. Import cookies or browse with this profile.</p>
                </div>
              ) : (
                <div className="max-h-[400px] overflow-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Name</TableHead>
                        <TableHead>Domain</TableHead>
                        <TableHead>Path</TableHead>
                        <TableHead>Expires</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {cookiesData.slice(0, 50).map((cookie, idx) => (
                        <TableRow key={idx}>
                          <TableCell className="font-mono text-xs">{cookie.name}</TableCell>
                          <TableCell className="text-xs">{cookie.domain}</TableCell>
                          <TableCell className="text-xs">{cookie.path}</TableCell>
                          <TableCell className="text-xs">
                            {cookie.expires ? new Date(cookie.expires * 1000).toLocaleDateString() : 'Session'}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                  {cookiesData.length > 50 && (
                    <p className="text-xs text-muted-foreground text-center mt-2">
                      Showing 50 of {cookiesData.length} cookies
                    </p>
                  )}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Bookmarks Section */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Bookmarks</CardTitle>
                  <CardDescription>
                    {bookmarksData?.total || 0} bookmarks
                    <span className="ml-2 text-green-600 dark:text-green-400">(Syncs to Chrome's bookmark bar)</span>
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <Button size="sm" onClick={() => setAddBookmarkOpen(true)}>
                    <Plus className="h-4 w-4 mr-2" />
                    Add Bookmark
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleClearAllBookmarks}
                    disabled={deleteAllBookmarks.isPending || !bookmarksData?.items?.length}
                  >
                    <Trash2 className="h-4 w-4 mr-2" />
                    Clear All
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {!bookmarksData?.items?.length ? (
                <div className="text-center py-8 text-muted-foreground">
                  <Bookmark className="h-12 w-12 mx-auto mb-4 opacity-50" />
                  <p>No bookmarks yet. Add bookmarks to organize your browsing.</p>
                </div>
              ) : (
                <div className="max-h-[400px] overflow-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Title</TableHead>
                        <TableHead>URL</TableHead>
                        <TableHead>Folder</TableHead>
                        <TableHead className="w-[50px]"></TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {bookmarksData.items.map((bookmark) => (
                        <TableRow key={bookmark.id}>
                          <TableCell className="font-medium">{bookmark.title}</TableCell>
                          <TableCell className="text-xs max-w-[200px] truncate">
                            <a href={bookmark.url} target="_blank" rel="noopener noreferrer" className="text-blue-500 hover:underline">
                              {bookmark.url}
                            </a>
                          </TableCell>
                          <TableCell className="text-xs">{bookmark.folder || '-'}</TableCell>
                          <TableCell>
                            <Button variant="ghost" size="icon" onClick={() => handleDeleteBookmark(bookmark.id)}>
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Sessions Section */}
          <Card>
            <CardHeader>
              <CardTitle>Session Management</CardTitle>
              <CardDescription>
                Export or restore browser sessions
                <span className="ml-2 text-green-600 dark:text-green-400">(Works on running or stopped browser)</span>
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <p className="text-sm text-muted-foreground">
                    Export cookies, localStorage, and optionally the entire user data directory.
                  </p>
                  <Button onClick={() => setExportSessionOpen(true)} className="w-full">
                    <Download className="h-4 w-4 mr-2" />
                    Export Session
                  </Button>
                </div>
                <div className="space-y-2">
                  <p className="text-sm text-muted-foreground">
                    Restore session data from an export file to this profile.
                  </p>
                  <Button variant="outline" onClick={() => setRestoreSessionOpen(true)} className="w-full">
                    <Upload className="h-4 w-4 mr-2" />
                    Restore Session
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ===== EXTENSIONS TAB ===== */}
        <TabsContent value="extensions" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Attached Extension Packs</CardTitle>
              <CardDescription>Extension packs currently attached to this profile</CardDescription>
            </CardHeader>
            <CardContent>
              {!profileExtPacks?.length ? (
                <div className="text-center py-8 text-muted-foreground">
                  <Puzzle className="h-12 w-12 mx-auto mb-4 opacity-50" />
                  <p>No extension packs attached. Attach packs from available list below.</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {profileExtPacks.map((pack) => (
                    <div key={pack.id} className="flex items-center justify-between p-3 border rounded">
                      <div>
                        <h4 className="font-medium">{pack.name}</h4>
                        <p className="text-xs text-muted-foreground">{pack.extensions?.length || 0} extensions</p>
                      </div>
                      <Button variant="outline" size="sm" onClick={() => handleDetachExtPack(pack.id)} disabled={detachExtPack.isPending}>
                        Detach
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Available Extension Packs</CardTitle>
              <CardDescription>Attach extension packs to this profile</CardDescription>
            </CardHeader>
            <CardContent>
              {!allExtPacks?.items?.length ? (
                <p className="text-muted-foreground text-center py-4">
                  No extension packs available. Create packs in the Extensions page.
                </p>
              ) : (
                <div className="space-y-2">
                  {allExtPacks.items
                    .filter((pack) => !profileExtPacks?.some((p) => p.id === pack.id))
                    .map((pack) => (
                      <div key={pack.id} className="flex items-center justify-between p-3 border rounded">
                        <div>
                          <h4 className="font-medium">{pack.name}</h4>
                          <p className="text-xs text-muted-foreground">{pack.extensions?.length || 0} extensions</p>
                        </div>
                        <Button size="sm" onClick={() => handleAttachExtPack(pack.id)} disabled={attachExtPack.isPending}>
                          Attach
                        </Button>
                      </div>
                    ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* ===== NETWORK TAB ===== */}
        <TabsContent value="network" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>TLS Profile</CardTitle>
              <CardDescription>Configure TLS/JA3 fingerprint for this profile</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-2">
                <Label htmlFor="tls-profile">Select TLS Profile</Label>
                <Select
                  value={(profile.config as Record<string, unknown>)?.tls_profile_id as string || 'none'}
                  onValueChange={() => { markChanged(); }}
                >
                  <SelectTrigger id="tls-profile">
                    <SelectValue placeholder="Select a TLS profile" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">No TLS profile (browser default)</SelectItem>
                    {tlsProfilesData?.items?.map((tlsProfile) => (
                      <SelectItem key={tlsProfile.id} value={tlsProfile.id}>{tlsProfile.name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <p className="text-xs text-muted-foreground">TLS profiles allow customizing network-level fingerprints</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>DNS Resolver</CardTitle>
              <CardDescription>Configure DNS resolution for this profile</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-2">
                <Label htmlFor="dns-resolver">Select DNS Resolver</Label>
                <Select
                  value={(profile.config as Record<string, unknown>)?.dns_resolver_id as string || 'none'}
                  onValueChange={() => { markChanged(); }}
                >
                  <SelectTrigger id="dns-resolver">
                    <SelectValue placeholder="Select a DNS resolver" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">System default DNS</SelectItem>
                    {dnsResolversData?.items?.map((resolver) => (
                      <SelectItem key={resolver.id} value={resolver.id}>{resolver.name} ({resolver.resolver_type})</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <p className="text-xs text-muted-foreground">Custom DNS resolvers can enhance privacy and bypass restrictions</p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ===== SETTINGS & TEST TAB ===== */}
        <TabsContent value="settings-test" className="space-y-4">
          {/* Current Settings Summary */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Settings2 className="h-5 w-5" />
                Current Profile Settings
              </CardTitle>
              <CardDescription>Summary of all saved fingerprint settings for this profile</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="max-h-[400px] overflow-auto">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="w-[180px]">Category</TableHead>
                      <TableHead className="w-[200px]">Setting</TableHead>
                      <TableHead>Value</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {/* Browser Identity */}
                    <TableRow>
                      <TableCell className="font-medium">Browser</TableCell>
                      <TableCell>Operating System</TableCell>
                      <TableCell className="font-mono text-xs">{operatingSystem}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Browser</TableCell>
                      <TableCell>User Agent</TableCell>
                      <TableCell className="font-mono text-xs max-w-[300px] truncate" title={userAgent}>{userAgent || '(default)'}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Browser</TableCell>
                      <TableCell>Locale</TableCell>
                      <TableCell className="font-mono text-xs">{locale}</TableCell>
                    </TableRow>

                    {/* Viewport */}
                    <TableRow>
                      <TableCell className="font-medium">Viewport</TableCell>
                      <TableCell>Screen Resolution</TableCell>
                      <TableCell className="font-mono text-xs">{screenWidth} x {screenHeight}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Viewport</TableCell>
                      <TableCell>Device Pixel Ratio</TableCell>
                      <TableCell className="font-mono text-xs">{devicePixelRatio}</TableCell>
                    </TableRow>

                    {/* Navigator */}
                    <TableRow>
                      <TableCell className="font-medium">Navigator</TableCell>
                      <TableCell>Platform</TableCell>
                      <TableCell className="font-mono text-xs">{platform}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Navigator</TableCell>
                      <TableCell>Hardware Concurrency</TableCell>
                      <TableCell className="font-mono text-xs">{hardwareConcurrency} cores</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Navigator</TableCell>
                      <TableCell>Device Memory</TableCell>
                      <TableCell className="font-mono text-xs">{deviceMemory} GB</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Navigator</TableCell>
                      <TableCell>Languages</TableCell>
                      <TableCell className="font-mono text-xs">{languages}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Navigator</TableCell>
                      <TableCell>Do Not Track</TableCell>
                      <TableCell className="font-mono text-xs">{doNotTrack ? 'Enabled' : 'Disabled'}</TableCell>
                    </TableRow>

                    {/* WebGL */}
                    <TableRow>
                      <TableCell className="font-medium">WebGL</TableCell>
                      <TableCell>Enabled</TableCell>
                      <TableCell className="font-mono text-xs">{webglEnabled ? 'Yes' : 'No'}</TableCell>
                    </TableRow>
                    {webglEnabled && (
                      <>
                        <TableRow>
                          <TableCell className="font-medium">WebGL</TableCell>
                          <TableCell>Vendor</TableCell>
                          <TableCell className="font-mono text-xs">{webglVendor}</TableCell>
                        </TableRow>
                        <TableRow>
                          <TableCell className="font-medium">WebGL</TableCell>
                          <TableCell>Unmasked Vendor</TableCell>
                          <TableCell className="font-mono text-xs">{webglUnmaskedVendor}</TableCell>
                        </TableRow>
                        <TableRow>
                          <TableCell className="font-medium">WebGL</TableCell>
                          <TableCell>Shader Noise</TableCell>
                          <TableCell className="font-mono text-xs">{webglNoiseEnabled ? `Enabled (${webglNoiseIntensity})` : 'Disabled'}</TableCell>
                        </TableRow>
                      </>
                    )}

                    {/* Canvas */}
                    <TableRow>
                      <TableCell className="font-medium">Canvas</TableCell>
                      <TableCell>Mode</TableCell>
                      <TableCell className="font-mono text-xs">{canvasMode}</TableCell>
                    </TableRow>

                    {/* Audio */}
                    <TableRow>
                      <TableCell className="font-medium">Audio</TableCell>
                      <TableCell>Mode</TableCell>
                      <TableCell className="font-mono text-xs">{audioContextMode}</TableCell>
                    </TableRow>

                    {/* WebGL Image & Metadata */}
                    <TableRow>
                      <TableCell className="font-medium">WebGL Image</TableCell>
                      <TableCell>Mode</TableCell>
                      <TableCell className="font-mono text-xs">{webglImageMode}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">WebGL Metadata</TableCell>
                      <TableCell>Mode</TableCell>
                      <TableCell className="font-mono text-xs">{webglMetadataMode}</TableCell>
                    </TableRow>

                    {/* WebRTC */}
                    <TableRow>
                      <TableCell className="font-medium">WebRTC</TableCell>
                      <TableCell>Mode</TableCell>
                      <TableCell className="font-mono text-xs">{webrtcMode}</TableCell>
                    </TableRow>

                    {/* Media Devices */}
                    <TableRow>
                      <TableCell className="font-medium">Media</TableCell>
                      <TableCell>Mask Devices</TableCell>
                      <TableCell className="font-mono text-xs">
                        {maskMediaDevices ? `${mediaMicrophones} mic, ${mediaCameras} cam, ${mediaSpeakers} spk` : 'Disabled'}
                      </TableCell>
                    </TableRow>

                    {/* Fonts */}
                    <TableRow>
                      <TableCell className="font-medium">Fonts</TableCell>
                      <TableCell>Masking</TableCell>
                      <TableCell className="font-mono text-xs">{fontMaskingEnabled ? `${fontCount} fonts visible` : 'Disabled'}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Fonts</TableCell>
                      <TableCell>Unicode Glyphs Protection</TableCell>
                      <TableCell className="font-mono text-xs">{unicodeGlyphsProtection ? 'Enabled' : 'Disabled'}</TableCell>
                    </TableRow>

                    {/* ClientRects */}
                    <TableRow>
                      <TableCell className="font-medium">ClientRects</TableCell>
                      <TableCell>Noise</TableCell>
                      <TableCell className="font-mono text-xs">{clientRectsEnabled ? `Enabled (${clientRectsNoise.toFixed(2)})` : 'Disabled'}</TableCell>
                    </TableRow>

                    {/* Proxy */}
                    <TableRow>
                      <TableCell className="font-medium">Proxy</TableCell>
                      <TableCell>Server</TableCell>
                      <TableCell className="font-mono text-xs">{proxyServer || '(none)'}</TableCell>
                    </TableRow>

                    {/* Timezone */}
                    <TableRow>
                      <TableCell className="font-medium">Time/Geo</TableCell>
                      <TableCell>Timezone</TableCell>
                      <TableCell className="font-mono text-xs">{timezoneId || '(auto)'}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Time/Geo</TableCell>
                      <TableCell>Fill Timezone Based on IP</TableCell>
                      <TableCell className="font-mono text-xs">{fillTimezoneBasedOnIp ? 'Yes' : 'No'}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Time/Geo</TableCell>
                      <TableCell>Geolocation Behaviour</TableCell>
                      <TableCell className="font-mono text-xs">{geolocationBehaviour}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Time/Geo</TableCell>
                      <TableCell>Fill Geolocation Based on IP</TableCell>
                      <TableCell className="font-mono text-xs">{fillGeolocationBasedOnIp ? 'Yes' : 'No'}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Time/Geo</TableCell>
                      <TableCell>Custom Geolocation</TableCell>
                      <TableCell className="font-mono text-xs">
                        {geolocationEnabled ? `${geoLatitude}, ${geoLongitude}` : 'Disabled'}
                      </TableCell>
                    </TableRow>

                    {/* Browser Features */}
                    <TableRow>
                      <TableCell className="font-medium">Browser</TableCell>
                      <TableCell>Allow Webcam Access</TableCell>
                      <TableCell className="font-mono text-xs">{allowWebcamAccess ? 'Yes' : 'No'}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Browser</TableCell>
                      <TableCell>Active Session Lock</TableCell>
                      <TableCell className="font-mono text-xs">{activeSessionLock ? 'Yes' : 'No'}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Browser</TableCell>
                      <TableCell>Show Profile Name</TableCell>
                      <TableCell className="font-mono text-xs">{showProfileNameInBrowser ? 'Yes' : 'No'}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell className="font-medium">Navigator</TableCell>
                      <TableCell>Fill Language Based on IP</TableCell>
                      <TableCell className="font-mono text-xs">{fillLanguageBasedOnIp ? 'Yes' : 'No'}</TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </div>
            </CardContent>
          </Card>

          {/* Fingerprint Test */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <FlaskConical className="h-5 w-5" />
                    Fingerprint Test
                  </CardTitle>
                  <CardDescription>
                    Launch the profile and verify that fingerprint settings are correctly applied
                  </CardDescription>
                </div>
                <Button
                  onClick={async () => {
                    setFingerprintTestResult(null);
                    try {
                      const result = await testFingerprint.mutateAsync({
                        profileId: id || '',
                        testUrl: testUrl,
                      });
                      setFingerprintTestResult(result);
                    } catch (error) {
                      console.error('Fingerprint test failed:', error);
                    }
                  }}
                  disabled={testFingerprint.isPending || !id}
                >
                  {testFingerprint.isPending ? (
                    <>
                      <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                      Testing...
                    </>
                  ) : (
                    <>
                      <Play className="mr-2 h-4 w-4" />
                      Run Test
                    </>
                  )}
                </Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-2">
                <Label htmlFor="test-url">Test URL</Label>
                <Input
                  id="test-url"
                  value={testUrl}
                  onChange={(e) => setTestUrl(e.target.value)}
                  placeholder="https://browserleaks.com/javascript"
                />
                <p className="text-xs text-muted-foreground">
                  The test will launch the browser, navigate to this URL, and compare actual values with saved settings
                </p>
              </div>

              {testFingerprint.isPending && (
                <div className="text-center py-8">
                  <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-muted-foreground" />
                  <p className="text-muted-foreground">Running fingerprint test...</p>
                  <p className="text-xs text-muted-foreground mt-2">This may take up to 30 seconds</p>
                </div>
              )}

              {fingerprintTestResult && (
                <div className="space-y-4">
                  {/* Test Summary */}
                  <div className="grid grid-cols-4 gap-4">
                    <Card>
                      <CardContent className="pt-4">
                        <div className="text-2xl font-bold">{fingerprintTestResult.total_tests}</div>
                        <p className="text-xs text-muted-foreground">Total Tests</p>
                      </CardContent>
                    </Card>
                    <Card className="border-green-500/50">
                      <CardContent className="pt-4">
                        <div className="text-2xl font-bold text-green-500">{fingerprintTestResult.passed}</div>
                        <p className="text-xs text-muted-foreground">Passed</p>
                      </CardContent>
                    </Card>
                    <Card className="border-red-500/50">
                      <CardContent className="pt-4">
                        <div className="text-2xl font-bold text-red-500">{fingerprintTestResult.failed}</div>
                        <p className="text-xs text-muted-foreground">Failed</p>
                      </CardContent>
                    </Card>
                    <Card>
                      <CardContent className="pt-4">
                        <div className="text-2xl font-bold">{fingerprintTestResult.pass_rate.toFixed(0)}%</div>
                        <p className="text-xs text-muted-foreground">Pass Rate</p>
                      </CardContent>
                    </Card>
                  </div>

                  {/* Anti-Detection Status - All 9 Protection Systems */}
                  <div className="p-3 bg-muted rounded-lg">
                    <div className="text-xs font-medium text-muted-foreground mb-2">Anti-Detection Status (9 Systems)</div>
                    <div className="grid grid-cols-3 sm:grid-cols-5 lg:grid-cols-9 gap-2">
                      <div className="flex items-center gap-1 text-xs">
                        {fingerprintTestResult.script_loaded ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>Script</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        {fingerprintTestResult.navigator_overridden ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>Navigator</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        {fingerprintTestResult.webgl_poisoned ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>WebGL</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        {fingerprintTestResult.canvas_protected ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>Canvas</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        {fingerprintTestResult.audio_protected ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>Audio</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        {fingerprintTestResult.media_protected ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>Media</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        {(fingerprintTestResult as any).clientrects_protected ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>Rects</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        {(fingerprintTestResult as any).fonts_protected ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>Fonts</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        {(fingerprintTestResult as any).webrtc_protected ? (
                          <CheckCircle className="h-3 w-3 text-green-500 flex-shrink-0" />
                        ) : (
                          <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                        )}
                        <span>WebRTC</span>
                      </div>
                    </div>
                  </div>

                  {/* Category Summary - 13 Categories, 63 Features */}
                  <div className="p-3 bg-muted/50 rounded-lg">
                    <div className="text-xs font-medium text-muted-foreground mb-2">
                      Test Coverage: {fingerprintTestResult.total_tests} Features across 13 Categories
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {(() => {
                        const categories = fingerprintTestResult.results.reduce((acc, r) => {
                          if (!acc[r.category]) acc[r.category] = { passed: 0, total: 0 };
                          acc[r.category].total++;
                          if (r.match) acc[r.category].passed++;
                          return acc;
                        }, {} as Record<string, { passed: number; total: number }>);

                        return Object.entries(categories).map(([cat, stats]) => (
                          <span
                            key={cat}
                            className={`px-2 py-0.5 rounded text-xs ${
                              stats.passed === stats.total
                                ? 'bg-green-500/10 text-green-500 border border-green-500/20'
                                : 'bg-red-500/10 text-red-500 border border-red-500/20'
                            }`}
                          >
                            {cat}: {stats.passed}/{stats.total}
                          </span>
                        ));
                      })()}
                    </div>
                  </div>

                  {fingerprintTestResult.error && (
                    <div className="flex items-center gap-2 p-3 bg-red-500/10 border border-red-500/50 rounded-lg">
                      <AlertCircle className="h-4 w-4 text-red-500" />
                      <span className="text-sm text-red-500">{fingerprintTestResult.error}</span>
                    </div>
                  )}

                  {/* Detailed Results - 63+ Features with Filtering */}
                  <div className="space-y-2">
                    {/* Filter Controls */}
                    <div className="flex items-center gap-2 text-xs">
                      <span className="text-muted-foreground">Filter:</span>
                      <button
                        className="px-2 py-1 rounded bg-muted hover:bg-muted/80"
                        onClick={() => {
                          const table = document.getElementById('fingerprint-results-table');
                          if (table) {
                            table.querySelectorAll('tr[data-match]').forEach(row => {
                              (row as HTMLElement).style.display = '';
                            });
                          }
                        }}
                      >
                        All ({fingerprintTestResult.total_tests})
                      </button>
                      <button
                        className="px-2 py-1 rounded bg-red-500/10 text-red-500 hover:bg-red-500/20"
                        onClick={() => {
                          const table = document.getElementById('fingerprint-results-table');
                          if (table) {
                            table.querySelectorAll('tr[data-match]').forEach(row => {
                              const match = row.getAttribute('data-match');
                              (row as HTMLElement).style.display = match === 'false' ? '' : 'none';
                            });
                          }
                        }}
                      >
                        Failed ({fingerprintTestResult.failed})
                      </button>
                      <button
                        className="px-2 py-1 rounded bg-green-500/10 text-green-500 hover:bg-green-500/20"
                        onClick={() => {
                          const table = document.getElementById('fingerprint-results-table');
                          if (table) {
                            table.querySelectorAll('tr[data-match]').forEach(row => {
                              const match = row.getAttribute('data-match');
                              (row as HTMLElement).style.display = match === 'true' ? '' : 'none';
                            });
                          }
                        }}
                      >
                        Passed ({fingerprintTestResult.passed})
                      </button>
                    </div>

                    {/* Results Table */}
                    <div className="max-h-[500px] overflow-auto border rounded-lg">
                      <Table id="fingerprint-results-table">
                        <TableHeader className="sticky top-0 bg-background">
                          <TableRow>
                            <TableHead className="w-[40px]"></TableHead>
                            <TableHead className="w-[130px]">Category</TableHead>
                            <TableHead className="w-[180px]">Setting</TableHead>
                            <TableHead>Expected</TableHead>
                            <TableHead>Actual</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {fingerprintTestResult.results.map((result, idx) => (
                            <TableRow
                              key={idx}
                              data-match={result.match}
                              className={result.match ? 'hover:bg-muted/50' : 'bg-red-500/5 hover:bg-red-500/10'}
                            >
                              <TableCell className="py-1">
                                {result.match ? (
                                  <CheckCircle className="h-4 w-4 text-green-500" />
                                ) : (
                                  <XCircle className="h-4 w-4 text-red-500" />
                                )}
                              </TableCell>
                              <TableCell className="text-xs py-1">
                                <span className={`px-1.5 py-0.5 rounded ${
                                  result.category === 'Anti-Detection' ? 'bg-purple-500/10 text-purple-500' :
                                  result.category === 'Navigator' ? 'bg-blue-500/10 text-blue-500' :
                                  result.category === 'WebGL' ? 'bg-orange-500/10 text-orange-500' :
                                  result.category === 'Canvas' ? 'bg-pink-500/10 text-pink-500' :
                                  result.category === 'Audio' ? 'bg-cyan-500/10 text-cyan-500' :
                                  result.category === 'Media' ? 'bg-amber-500/10 text-amber-500' :
                                  result.category === 'Fonts' ? 'bg-indigo-500/10 text-indigo-500' :
                                  result.category === 'WebRTC' ? 'bg-rose-500/10 text-rose-500' :
                                  result.category === 'Time/Geo' ? 'bg-emerald-500/10 text-emerald-500' :
                                  'bg-muted'
                                }`}>
                                  {result.category}
                                </span>
                              </TableCell>
                              <TableCell className="font-medium text-xs py-1">{result.setting}</TableCell>
                              <TableCell className="font-mono text-xs py-1 max-w-[180px]">
                                <span className="block truncate" title={String(result.saved)}>
                                  {typeof result.saved === 'object' ? JSON.stringify(result.saved) : String(result.saved ?? 'N/A')}
                                </span>
                              </TableCell>
                              <TableCell className="font-mono text-xs py-1 max-w-[180px]">
                                <span className="block truncate" title={String(result.actual)}>
                                  {typeof result.actual === 'object' ? JSON.stringify(result.actual) : String(result.actual ?? 'N/A')}
                                </span>
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Comprehensive Multi-Platform Test */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Globe className="h-5 w-5" />
                    Comprehensive Multi-Platform Test
                  </CardTitle>
                  <CardDescription>
                    Test all 63 features across 11 platforms: BrowserLeaks (JS, Canvas, WebGL), PixelScan, CreepJS, Iphey, AmIUnique, Whoer, FingerprintJS, BrowserScan, Sannysoft
                  </CardDescription>
                </div>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      setShowTestHistory(!showTestHistory);
                      if (!showTestHistory) refetchTestHistory();
                    }}
                  >
                    {showTestHistory ? 'Hide History' : 'View History'}
                  </Button>
                  <Button
                    onClick={async () => {
                      setComprehensiveTestResult(null);
                      try {
                        const result = await comprehensiveTest.mutateAsync({
                          profileId: id || '',
                          timeoutSeconds: 300,
                        });
                        setComprehensiveTestResult(result);
                        refetchTestHistory();
                      } catch (error) {
                        console.error('Comprehensive test failed:', error);
                      }
                    }}
                    disabled={comprehensiveTest.isPending || !id}
                  >
                    {comprehensiveTest.isPending ? (
                      <>
                        <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                        Testing All Platforms...
                      </>
                    ) : (
                      <>
                        <Play className="mr-2 h-4 w-4" />
                        Run Full Test
                      </>
                    )}
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {comprehensiveTest.isPending && (
                <div className="text-center py-8">
                  <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-muted-foreground" />
                  <p className="text-muted-foreground">Running comprehensive test across all platforms...</p>
                  <p className="text-xs text-muted-foreground mt-2">Testing: BrowserLeaks (JS, Canvas, WebGL), PixelScan, CreepJS, Iphey, AmIUnique, Whoer, FingerprintJS, BrowserScan, Sannysoft</p>
                  <p className="text-xs text-muted-foreground">This may take several minutes</p>
                </div>
              )}

              {/* Test History */}
              {showTestHistory && testHistory && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-medium">Test History ({testHistory.total} tests stored)</h4>
                    <div className="flex items-center gap-2">
                      {selectedTestIds.length > 0 && (
                        <>
                          <Badge variant="secondary">{selectedTestIds.length} selected</Badge>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => setSelectedTestIds([])}
                          >
                            Clear
                          </Button>
                          <Button
                            size="sm"
                            onClick={async () => {
                              try {
                                const result = await rebuildMatrix.mutateAsync({
                                  profileId: id || '',
                                  testIds: selectedTestIds,
                                });
                                setComprehensiveTestResult(result);
                                setSelectedTestIds([]);
                              } catch (error) {
                                console.error('Failed to rebuild matrix:', error);
                              }
                            }}
                            disabled={rebuildMatrix.isPending}
                          >
                            {rebuildMatrix.isPending ? 'Rebuilding...' : 'Restore Matrix'}
                          </Button>
                        </>
                      )}
                    </div>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Select tests from the same comprehensive run (5 platforms) to restore the full matrix view
                  </p>
                  <div className="max-h-[250px] overflow-auto border rounded-lg">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="w-[40px]">
                            <input
                              type="checkbox"
                              className="rounded"
                              checked={selectedTestIds.length === testHistory.items.length && testHistory.items.length > 0}
                              onChange={(e) => {
                                if (e.target.checked) {
                                  setSelectedTestIds(testHistory.items.map(t => t.test_id));
                                } else {
                                  setSelectedTestIds([]);
                                }
                              }}
                            />
                          </TableHead>
                          <TableHead>Date</TableHead>
                          <TableHead>Platform</TableHead>
                          <TableHead>Passed</TableHead>
                          <TableHead>Failed</TableHead>
                          <TableHead>Rate</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {testHistory.items.map((test) => (
                          <TableRow
                            key={test.test_id}
                            className={selectedTestIds.includes(test.test_id) ? 'bg-primary/5' : ''}
                          >
                            <TableCell className="py-1">
                              <input
                                type="checkbox"
                                className="rounded"
                                checked={selectedTestIds.includes(test.test_id)}
                                onChange={(e) => {
                                  if (e.target.checked) {
                                    setSelectedTestIds([...selectedTestIds, test.test_id]);
                                  } else {
                                    setSelectedTestIds(selectedTestIds.filter(id => id !== test.test_id));
                                  }
                                }}
                              />
                            </TableCell>
                            <TableCell className="text-xs py-1">
                              {new Date(test.tested_at * 1000).toLocaleString()}
                            </TableCell>
                            <TableCell className="text-xs py-1">
                              {test.test_url.includes('browserleaks.com/javascript') ? 'BL JavaScript' :
                               test.test_url.includes('browserleaks.com/canvas') ? 'BL Canvas' :
                               test.test_url.includes('browserleaks.com/webgl') ? 'BL WebGL' :
                               test.test_url.includes('pixelscan.net') ? 'PixelScan' :
                               test.test_url.includes('creepjs') ? 'CreepJS' :
                               test.test_url.includes('iphey.com') ? 'Iphey' :
                               test.test_url.includes('amiunique.org') ? 'AmIUnique' :
                               test.test_url.includes('whoer.net') ? 'Whoer' :
                               test.test_url.includes('fingerprint.com') ? 'FingerprintJS' :
                               test.test_url.includes('browserscan.net') ? 'BrowserScan' :
                               test.test_url.includes('sannysoft.com') ? 'Sannysoft' :
                               test.test_url.split('/').pop() || 'Unknown'}
                            </TableCell>
                            <TableCell className="text-xs py-1 text-green-500">{test.passed}</TableCell>
                            <TableCell className="text-xs py-1 text-red-500">{test.failed}</TableCell>
                            <TableCell className="text-xs py-1">{test.pass_rate.toFixed(1)}%</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                </div>
              )}

              {comprehensiveTestResult && (
                <div className="space-y-4">
                  {/* Overall Summary */}
                  <div className="grid grid-cols-5 gap-3">
                    <Card>
                      <CardContent className="pt-3 pb-2">
                        <div className="text-xl font-bold">{comprehensiveTestResult.total_features}</div>
                        <p className="text-xs text-muted-foreground">Features</p>
                      </CardContent>
                    </Card>
                    <Card>
                      <CardContent className="pt-3 pb-2">
                        <div className="text-xl font-bold">{comprehensiveTestResult.total_platforms}</div>
                        <p className="text-xs text-muted-foreground">Platforms</p>
                      </CardContent>
                    </Card>
                    <Card className="border-green-500/50">
                      <CardContent className="pt-3 pb-2">
                        <div className="text-xl font-bold text-green-500">{comprehensiveTestResult.overall_passed}</div>
                        <p className="text-xs text-muted-foreground">Passed</p>
                      </CardContent>
                    </Card>
                    <Card className="border-red-500/50">
                      <CardContent className="pt-3 pb-2">
                        <div className="text-xl font-bold text-red-500">{comprehensiveTestResult.overall_failed}</div>
                        <p className="text-xs text-muted-foreground">Failed</p>
                      </CardContent>
                    </Card>
                    <Card>
                      <CardContent className="pt-3 pb-2">
                        <div className="text-xl font-bold">{comprehensiveTestResult.overall_pass_rate.toFixed(1)}%</div>
                        <p className="text-xs text-muted-foreground">Pass Rate</p>
                      </CardContent>
                    </Card>
                  </div>

                  {/* Platform Results Summary */}
                  <div className="p-3 bg-muted rounded-lg">
                    <div className="text-xs font-medium text-muted-foreground mb-2">Platform Results</div>
                    <div className="grid grid-cols-5 gap-2">
                      {comprehensiveTestResult.platform_results.map((plat) => (
                        <div key={plat.platform_id} className={`p-2 rounded text-center ${plat.success ? 'bg-background' : 'bg-red-500/10'}`}>
                          <div className="text-xs font-medium truncate">{plat.platform_name.replace('BrowserLeaks ', '')}</div>
                          {plat.success ? (
                            <>
                              <div className="text-lg font-bold">{plat.pass_rate.toFixed(0)}%</div>
                              <div className="text-xs text-muted-foreground">{plat.passed}/{plat.total_tests}</div>
                            </>
                          ) : (
                            <div className="text-xs text-red-500">{plat.error || 'Failed'}</div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Protection Summary Across Platforms */}
                  <div className="p-3 bg-muted/50 rounded-lg">
                    <div className="text-xs font-medium text-muted-foreground mb-2">Protection Status Across Platforms</div>
                    <div className="overflow-x-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[100px]">Protection</TableHead>
                            {comprehensiveTestResult.platform_results.filter(p => p.success).map(p => (
                              <TableHead key={p.platform_id} className="text-center text-xs">{p.platform_name.replace('BrowserLeaks ', '')}</TableHead>
                            ))}
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {['script_loaded', 'navigator_overridden', 'webgl_poisoned', 'canvas_protected', 'audio_protected', 'media_protected', 'clientrects_protected', 'fonts_protected', 'webrtc_protected'].map(system => (
                            <TableRow key={system}>
                              <TableCell className="text-xs font-medium">
                                {system.replace('_', ' ').replace(/_/g, ' ').split(' ').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')}
                              </TableCell>
                              {comprehensiveTestResult.platform_results.filter(p => p.success).map(p => (
                                <TableCell key={p.platform_id} className="text-center">
                                  {(p as unknown as Record<string, boolean>)[system] ? (
                                    <CheckCircle className="h-4 w-4 text-green-500 mx-auto" />
                                  ) : (
                                    <XCircle className="h-4 w-4 text-red-500 mx-auto" />
                                  )}
                                </TableCell>
                              ))}
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </div>

                  {/* Feature Matrix */}
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <h4 className="text-sm font-medium">Feature Matrix ({comprehensiveTestResult.feature_matrix.length} features)</h4>
                      <Badge variant="outline">{comprehensiveTestResult.test_ids.length} tests stored</Badge>
                    </div>
                    <div className="max-h-[400px] overflow-auto border rounded-lg">
                      <Table>
                        <TableHeader className="sticky top-0 bg-background">
                          <TableRow>
                            <TableHead className="w-[120px]">Category</TableHead>
                            <TableHead className="w-[150px]">Feature</TableHead>
                            <TableHead className="w-[120px]">Saved Value</TableHead>
                            {comprehensiveTestResult.platform_results.filter(p => p.success).map(p => (
                              <TableHead key={p.platform_id} className="text-center w-[80px] text-xs">
                                {p.platform_name.replace('BrowserLeaks ', '').substring(0, 10)}
                              </TableHead>
                            ))}
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {comprehensiveTestResult.feature_matrix.map((row, idx) => {
                            const allPass = Object.values(row.platform_results).every(v => v);
                            const allFail = Object.values(row.platform_results).every(v => !v);
                            return (
                              <TableRow
                                key={idx}
                                className={allFail ? 'bg-red-500/5' : allPass ? '' : 'bg-yellow-500/5'}
                              >
                                <TableCell className="text-xs py-1">
                                  <span className={`px-1.5 py-0.5 rounded ${
                                    row.category === 'Anti-Detection' ? 'bg-purple-500/10 text-purple-500' :
                                    row.category === 'Navigator' ? 'bg-blue-500/10 text-blue-500' :
                                    row.category === 'WebGL' ? 'bg-orange-500/10 text-orange-500' :
                                    row.category === 'Canvas' ? 'bg-pink-500/10 text-pink-500' :
                                    row.category === 'Audio' ? 'bg-cyan-500/10 text-cyan-500' :
                                    row.category === 'Media' ? 'bg-amber-500/10 text-amber-500' :
                                    row.category === 'Fonts' ? 'bg-indigo-500/10 text-indigo-500' :
                                    row.category === 'WebRTC' ? 'bg-rose-500/10 text-rose-500' :
                                    row.category === 'Time/Geo' ? 'bg-emerald-500/10 text-emerald-500' :
                                    'bg-muted'
                                  }`}>
                                    {row.category}
                                  </span>
                                </TableCell>
                                <TableCell className="text-xs py-1 font-medium">{row.setting}</TableCell>
                                <TableCell className="text-xs py-1 font-mono max-w-[120px] truncate" title={String(row.saved_value)}>
                                  {typeof row.saved_value === 'object' ? JSON.stringify(row.saved_value) : String(row.saved_value ?? 'N/A')}
                                </TableCell>
                                {comprehensiveTestResult.platform_results.filter(p => p.success).map(p => (
                                  <TableCell key={p.platform_id} className="text-center py-1">
                                    {row.platform_results[p.platform_id] ? (
                                      <CheckCircle className="h-4 w-4 text-green-500 mx-auto" />
                                    ) : (
                                      <XCircle className="h-4 w-4 text-red-500 mx-auto" />
                                    )}
                                  </TableCell>
                                ))}
                              </TableRow>
                            );
                          })}
                        </TableBody>
                      </Table>
                    </div>
                  </div>

                  {/* Failed Features Detail */}
                  {comprehensiveTestResult.failed_features.length > 0 && (
                    <div className="p-3 bg-red-500/5 border border-red-500/20 rounded-lg">
                      <div className="text-xs font-medium text-red-500 mb-2">
                        Failed Features ({comprehensiveTestResult.failed_features.length})
                      </div>
                      <div className="space-y-1 max-h-[200px] overflow-auto">
                        {comprehensiveTestResult.failed_features.map((feat, idx) => (
                          <div key={idx} className="text-xs flex items-center gap-2">
                            <XCircle className="h-3 w-3 text-red-500 flex-shrink-0" />
                            <span className="font-medium">{String(feat.setting || feat.feature)}</span>
                            <span className="text-muted-foreground">
                              - Failed on: {Array.isArray(feat.failed_platforms) ? feat.failed_platforms.join(', ') : 'multiple platforms'}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Category Summaries */}
                  <div className="p-3 bg-muted/50 rounded-lg">
                    <div className="text-xs font-medium text-muted-foreground mb-2">Category Summaries</div>
                    <div className="flex flex-wrap gap-1">
                      {comprehensiveTestResult.category_summaries.map((cat) => (
                        <span
                          key={cat.category}
                          className={`px-2 py-0.5 rounded text-xs ${
                            cat.passed === cat.total_tests
                              ? 'bg-green-500/10 text-green-500 border border-green-500/20'
                              : cat.pass_rate >= 80
                              ? 'bg-yellow-500/10 text-yellow-500 border border-yellow-500/20'
                              : 'bg-red-500/10 text-red-500 border border-red-500/20'
                          }`}
                        >
                          {cat.category}: {cat.passed}/{cat.total_tests} ({cat.pass_rate.toFixed(0)}%)
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Test Metadata */}
                  <div className="text-xs text-muted-foreground text-center">
                    Tested at: {new Date(comprehensiveTestResult.tested_at * 1000).toLocaleString()}
                    {' | '}Test IDs: {comprehensiveTestResult.test_ids.join(', ').substring(0, 80)}...
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Add Bookmark Dialog */}
      <Dialog open={addBookmarkOpen} onOpenChange={setAddBookmarkOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Bookmark</DialogTitle>
            <DialogDescription>Add a new bookmark to this profile</DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="bookmark-title">Title</Label>
              <Input
                id="bookmark-title"
                value={newBookmarkTitle}
                onChange={(e) => setNewBookmarkTitle(e.target.value)}
                placeholder="My Bookmark"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="bookmark-url">URL</Label>
              <Input
                id="bookmark-url"
                value={newBookmarkUrl}
                onChange={(e) => setNewBookmarkUrl(e.target.value)}
                placeholder="https://example.com"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="bookmark-folder">Folder (optional)</Label>
              <Select value={newBookmarkFolderId} onValueChange={setNewBookmarkFolderId}>
                <SelectTrigger id="bookmark-folder">
                  <SelectValue placeholder="Select a folder" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">No folder</SelectItem>
                  {bookmarkFoldersData?.map((folder) => (
                    <SelectItem key={folder.name} value={folder.name}>{folder.name} ({folder.count})</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setAddBookmarkOpen(false)}>Cancel</Button>
            <Button onClick={handleAddBookmark} disabled={!newBookmarkTitle || !newBookmarkUrl || createBookmark.isPending}>
              {createBookmark.isPending ? 'Adding...' : 'Add Bookmark'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Export Session Dialog */}
      <Dialog open={exportSessionOpen} onOpenChange={setExportSessionOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Export Session</DialogTitle>
            <DialogDescription>Export this profile's session data</DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="flex items-center space-x-2">
              <input
                type="checkbox"
                id="include-user-data"
                checked={includeUserDataDir}
                onChange={(e) => setIncludeUserDataDir(e.target.checked)}
                className="rounded"
              />
              <Label htmlFor="include-user-data">
                Include full user_data_dir (larger file, includes history and cache)
              </Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setExportSessionOpen(false)}>Cancel</Button>
            <Button onClick={handleExportSession} disabled={exportSession.isPending}>
              {exportSession.isPending ? 'Exporting...' : 'Export'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Restore Session Dialog */}
      <Dialog open={restoreSessionOpen} onOpenChange={setRestoreSessionOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Restore Session</DialogTitle>
            <DialogDescription>Restore session data from an export file</DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="restore-path">Export File Path</Label>
              <Input
                id="restore-path"
                value={restorePath}
                onChange={(e) => setRestorePath(e.target.value)}
                placeholder="C:\path\to\export.json"
              />
              <p className="text-xs text-muted-foreground">
                Enter the full path to the export file on this machine
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setRestoreSessionOpen(false)}>Cancel</Button>
            <Button onClick={handleRestoreSession} disabled={!restorePath || restoreSession.isPending}>
              {restoreSession.isPending ? 'Restoring...' : 'Restore'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
