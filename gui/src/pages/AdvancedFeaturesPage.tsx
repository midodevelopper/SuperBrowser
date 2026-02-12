import { useState } from 'react';
import {
  useAdvancedPresets,
  useAdvancedDefaults,
  useValidateAdvancedConfig,
  AdvancedFeaturesConfig,
  ClientHintsPreset,
  WebGPUPreset,
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Switch } from '@/components/ui/switch';
import { Slider } from '@/components/ui/slider';
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@/components/ui/tabs';
import {
  Shield,
  Bot,
  Monitor,
  Lock,
  Battery,
  Wifi,
  Volume2,
  Play,
  RefreshCw,
  AlertTriangle,
  CheckCircle,
  Info,
  Cpu,
  Palette,
} from 'lucide-react';

export function AdvancedFeaturesPage() {
  const [activeTab, setActiveTab] = useState('overview');
  const [config, setConfig] = useState<AdvancedFeaturesConfig>({});

  const { data: presets, isLoading: presetsLoading } = useAdvancedPresets();
  const { data: defaults, isLoading: defaultsLoading } = useAdvancedDefaults();
  const validateConfig = useValidateAdvancedConfig();

  // Load defaults when available
  const handleLoadDefaults = () => {
    if (defaults) {
      setConfig(defaults);
    }
  };

  const handleValidate = async () => {
    try {
      await validateConfig.mutateAsync(config);
    } catch (error) {
      console.error('Validation failed:', error);
    }
  };

  const updateConfig = (section: keyof AdvancedFeaturesConfig, updates: Record<string, unknown>) => {
    setConfig((prev) => ({
      ...prev,
      [section]: {
        ...(prev[section] as Record<string, unknown> || {}),
        ...updates,
      },
    }));
  };

  const toggleSection = (section: keyof AdvancedFeaturesConfig, enabled: boolean) => {
    updateConfig(section, { enabled });
  };

  if (presetsLoading || defaultsLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Advanced Features</h1>
          <p className="text-muted-foreground">
            Configure advanced anti-detection features for browser profiles
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={handleLoadDefaults}>
            <RefreshCw className="mr-2 h-4 w-4" />
            Load Defaults
          </Button>
          <Button onClick={handleValidate} disabled={validateConfig.isPending}>
            {validateConfig.isPending ? 'Validating...' : 'Validate'}
          </Button>
        </div>
      </div>

      {/* Validation Results */}
      {validateConfig.data && (
        <Card className={validateConfig.data.valid ? 'border-green-500' : 'border-red-500'}>
          <CardHeader className="py-3">
            <div className="flex items-center gap-2">
              {validateConfig.data.valid ? (
                <CheckCircle className="h-5 w-5 text-green-500" />
              ) : (
                <AlertTriangle className="h-5 w-5 text-red-500" />
              )}
              <CardTitle className="text-lg">
                {validateConfig.data.valid ? 'Configuration Valid' : 'Validation Issues'}
              </CardTitle>
            </div>
          </CardHeader>
          {(validateConfig.data.errors || validateConfig.data.warnings) && (
            <CardContent className="py-2">
              {validateConfig.data.errors?.map((error, i) => (
                <div key={i} className="text-sm text-red-500 flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4" /> {error}
                </div>
              ))}
              {validateConfig.data.warnings?.map((warning, i) => (
                <div key={i} className="text-sm text-yellow-500 flex items-center gap-2">
                  <Info className="h-4 w-4" /> {warning}
                </div>
              ))}
            </CardContent>
          )}
        </Card>
      )}

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="critical">Critical</TabsTrigger>
          <TabsTrigger value="apis">APIs</TabsTrigger>
          <TabsTrigger value="media">Media</TabsTrigger>
          <TabsTrigger value="presets">Presets</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            <FeatureCard
              icon={Bot}
              title="Automation Masking"
              description="Hide webdriver, Selenium, Puppeteer markers"
              enabled={config.automation?.enabled}
              onToggle={(enabled) => toggleSection('automation', enabled)}
            />
            <FeatureCard
              icon={Monitor}
              title="Client Hints"
              description="Spoof SEC-CH-UA browser hints"
              enabled={config.client_hints?.enabled}
              onToggle={(enabled) => toggleSection('client_hints', enabled)}
            />
            <FeatureCard
              icon={Cpu}
              title="WebGPU"
              description="Spoof GPU fingerprint"
              enabled={config.webgpu?.enabled}
              onToggle={(enabled) => toggleSection('webgpu', enabled)}
            />
            <FeatureCard
              icon={Shield}
              title="Port Scan Protection"
              description="Block localhost port scanning"
              enabled={config.port_scan_protection?.enabled}
              onToggle={(enabled) => toggleSection('port_scan_protection', enabled)}
            />
            <FeatureCard
              icon={Lock}
              title="Privacy Mode"
              description="Hide incognito mode detection"
              enabled={config.privacy_mode?.enabled}
              onToggle={(enabled) => toggleSection('privacy_mode', enabled)}
            />
            <FeatureCard
              icon={Palette}
              title="Hardware Noise"
              description="Add noise to fingerprints"
              enabled={config.hardware_noise?.enabled}
              onToggle={(enabled) => toggleSection('hardware_noise', enabled)}
            />
          </div>
        </TabsContent>

        {/* Critical Features Tab */}
        <TabsContent value="critical" className="space-y-4">
          {/* Automation Masking */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Bot className="h-5 w-5" />
                  <CardTitle>Automation Masking</CardTitle>
                </div>
                <Switch
                  checked={config.automation?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('automation', enabled)}
                />
              </div>
              <CardDescription>
                Hide browser automation markers from detection scripts
              </CardDescription>
            </CardHeader>
            {config.automation?.enabled && (
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="hide-webdriver">Hide navigator.webdriver</Label>
                    <Checkbox
                      id="hide-webdriver"
                      checked={config.automation?.hide_webdriver ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('automation', { hide_webdriver: checked })
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="hide-selenium">Hide Selenium markers</Label>
                    <Checkbox
                      id="hide-selenium"
                      checked={config.automation?.hide_selenium ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('automation', { hide_selenium: checked })
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="hide-puppeteer">Hide Puppeteer markers</Label>
                    <Checkbox
                      id="hide-puppeteer"
                      checked={config.automation?.hide_puppeteer ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('automation', { hide_puppeteer: checked })
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="hide-playwright">Hide Playwright markers</Label>
                    <Checkbox
                      id="hide-playwright"
                      checked={config.automation?.hide_playwright ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('automation', { hide_playwright: checked })
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="fake-plugins">Fake browser plugins</Label>
                    <Checkbox
                      id="fake-plugins"
                      checked={config.automation?.fake_plugins ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('automation', { fake_plugins: checked })
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="fake-chrome-runtime">Fake Chrome runtime</Label>
                    <Checkbox
                      id="fake-chrome-runtime"
                      checked={config.automation?.fake_chrome_runtime ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('automation', { fake_chrome_runtime: checked })
                      }
                    />
                  </div>
                </div>
              </CardContent>
            )}
          </Card>

          {/* Client Hints */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Monitor className="h-5 w-5" />
                  <CardTitle>Client Hints</CardTitle>
                </div>
                <Switch
                  checked={config.client_hints?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('client_hints', enabled)}
                />
              </div>
              <CardDescription>
                Override SEC-CH-UA browser client hints
              </CardDescription>
            </CardHeader>
            {config.client_hints?.enabled && (
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label>Platform</Label>
                    <Select
                      value={config.client_hints?.platform || 'Windows'}
                      onValueChange={(value) =>
                        updateConfig('client_hints', { platform: value })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="Windows">Windows</SelectItem>
                        <SelectItem value="macOS">macOS</SelectItem>
                        <SelectItem value="Linux">Linux</SelectItem>
                        <SelectItem value="Android">Android</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>Architecture</Label>
                    <Select
                      value={config.client_hints?.architecture || 'x86'}
                      onValueChange={(value) =>
                        updateConfig('client_hints', { architecture: value })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="x86">x86</SelectItem>
                        <SelectItem value="arm">ARM</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>Bitness</Label>
                    <Select
                      value={config.client_hints?.bitness || '64'}
                      onValueChange={(value) =>
                        updateConfig('client_hints', { bitness: value })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="32">32-bit</SelectItem>
                        <SelectItem value="64">64-bit</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="mobile">Mobile device</Label>
                    <Checkbox
                      id="mobile"
                      checked={config.client_hints?.mobile || false}
                      onCheckedChange={(checked) =>
                        updateConfig('client_hints', { mobile: checked })
                      }
                    />
                  </div>
                </div>
                {presets?.client_hints && presets.client_hints.length > 0 && (
                  <div className="space-y-2">
                    <Label>Load from preset</Label>
                    <Select
                      onValueChange={(value) => {
                        const preset = presets.client_hints.find(
                          (p: ClientHintsPreset) => p.name === value
                        );
                        if (preset) {
                          updateConfig('client_hints', {
                            platform: preset.sec_ch_ua_platform,
                            platform_version: preset.sec_ch_ua_platform_version,
                            architecture: preset.sec_ch_ua_arch,
                            bitness: preset.sec_ch_ua_bitness,
                            mobile: preset.sec_ch_ua_mobile,
                            sec_ch_ua: preset.sec_ch_ua,
                            sec_ch_ua_full_version_list: preset.sec_ch_ua_full_version_list,
                          });
                        }
                      }}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Select a preset..." />
                      </SelectTrigger>
                      <SelectContent>
                        {presets.client_hints.map((preset: ClientHintsPreset) => (
                          <SelectItem key={preset.id} value={preset.name}>
                            {preset.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}
              </CardContent>
            )}
          </Card>

          {/* Port Scan Protection */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Shield className="h-5 w-5" />
                  <CardTitle>Port Scan Protection</CardTitle>
                </div>
                <Switch
                  checked={config.port_scan_protection?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('port_scan_protection', enabled)}
                />
              </div>
              <CardDescription>
                Block malicious scripts from scanning local ports
              </CardDescription>
            </CardHeader>
            {config.port_scan_protection?.enabled && (
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="block-localhost">Block localhost</Label>
                    <Checkbox
                      id="block-localhost"
                      checked={config.port_scan_protection?.block_localhost ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('port_scan_protection', { block_localhost: checked })
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="block-private">Block private networks</Label>
                    <Checkbox
                      id="block-private"
                      checked={config.port_scan_protection?.block_private_networks ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('port_scan_protection', { block_private_networks: checked })
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="fail-silently">Fail silently</Label>
                    <Checkbox
                      id="fail-silently"
                      checked={config.port_scan_protection?.fail_silently ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('port_scan_protection', { fail_silently: checked })
                      }
                    />
                  </div>
                </div>
              </CardContent>
            )}
          </Card>
        </TabsContent>

        {/* APIs Tab */}
        <TabsContent value="apis" className="space-y-4">
          {/* Battery API */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Battery className="h-5 w-5" />
                  <CardTitle>Battery API</CardTitle>
                </div>
                <Switch
                  checked={config.battery?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('battery', enabled)}
                />
              </div>
              <CardDescription>
                Spoof battery status to appear as desktop
              </CardDescription>
            </CardHeader>
            {config.battery?.enabled && (
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label>Battery Level: {((config.battery?.level ?? 1) * 100).toFixed(0)}%</Label>
                  <Slider
                    value={[config.battery?.level ?? 1]}
                    min={0}
                    max={1}
                    step={0.01}
                    onValueChange={([value]) =>
                      updateConfig('battery', { level: value })
                    }
                  />
                </div>
                <div className="flex items-center justify-between">
                  <Label htmlFor="charging">Charging</Label>
                  <Checkbox
                    id="charging"
                    checked={config.battery?.charging ?? true}
                    onCheckedChange={(checked) =>
                      updateConfig('battery', { charging: checked })
                    }
                  />
                </div>
              </CardContent>
            )}
          </Card>

          {/* Network Info API */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Wifi className="h-5 w-5" />
                  <CardTitle>Network Information API</CardTitle>
                </div>
                <Switch
                  checked={config.network_info?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('network_info', enabled)}
                />
              </div>
              <CardDescription>
                Spoof connection type and speed
              </CardDescription>
            </CardHeader>
            {config.network_info?.enabled && (
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label>Effective Type</Label>
                    <Select
                      value={config.network_info?.effective_type || '4g'}
                      onValueChange={(value) =>
                        updateConfig('network_info', { effective_type: value })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="slow-2g">Slow 2G</SelectItem>
                        <SelectItem value="2g">2G</SelectItem>
                        <SelectItem value="3g">3G</SelectItem>
                        <SelectItem value="4g">4G</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>RTT (ms)</Label>
                    <Input
                      type="number"
                      value={config.network_info?.rtt ?? 50}
                      onChange={(e) =>
                        updateConfig('network_info', { rtt: parseInt(e.target.value) })
                      }
                    />
                  </div>
                </div>
              </CardContent>
            )}
          </Card>

          {/* Permissions API */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Lock className="h-5 w-5" />
                  <CardTitle>Permissions API</CardTitle>
                </div>
                <Switch
                  checked={config.permissions?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('permissions', enabled)}
                />
              </div>
              <CardDescription>
                Override permission states
              </CardDescription>
            </CardHeader>
            {config.permissions?.enabled && (
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label>Geolocation</Label>
                    <Select
                      value={config.permissions?.geolocation || 'prompt'}
                      onValueChange={(value) =>
                        updateConfig('permissions', { geolocation: value })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="prompt">Prompt</SelectItem>
                        <SelectItem value="granted">Granted</SelectItem>
                        <SelectItem value="denied">Denied</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>Notifications</Label>
                    <Select
                      value={config.permissions?.notifications || 'prompt'}
                      onValueChange={(value) =>
                        updateConfig('permissions', { notifications: value })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="prompt">Prompt</SelectItem>
                        <SelectItem value="granted">Granted</SelectItem>
                        <SelectItem value="denied">Denied</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
              </CardContent>
            )}
          </Card>
        </TabsContent>

        {/* Media Tab */}
        <TabsContent value="media" className="space-y-4">
          {/* Speech Synthesis */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Volume2 className="h-5 w-5" />
                  <CardTitle>Speech Synthesis</CardTitle>
                </div>
                <Switch
                  checked={config.speech_synthesis?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('speech_synthesis', enabled)}
                />
              </div>
              <CardDescription>
                Override available speech voices
              </CardDescription>
            </CardHeader>
            {config.speech_synthesis?.enabled && (
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <Label htmlFor="match-os">Match OS voices</Label>
                  <Checkbox
                    id="match-os"
                    checked={config.speech_synthesis?.match_os ?? true}
                    onCheckedChange={(checked) =>
                      updateConfig('speech_synthesis', { match_os: checked })
                    }
                  />
                </div>
              </CardContent>
            )}
          </Card>

          {/* DRM */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Play className="h-5 w-5" />
                  <CardTitle>DRM Capabilities</CardTitle>
                </div>
                <Switch
                  checked={config.drm?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('drm', enabled)}
                />
              </div>
              <CardDescription>
                Spoof DRM/EME support levels
              </CardDescription>
            </CardHeader>
            {config.drm?.enabled && (
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="widevine">Widevine</Label>
                    <Checkbox
                      id="widevine"
                      checked={config.drm?.widevine_enabled ?? true}
                      onCheckedChange={(checked) =>
                        updateConfig('drm', { widevine_enabled: checked })
                      }
                    />
                  </div>
                  {config.drm?.widevine_enabled && (
                    <div className="space-y-2">
                      <Label>Widevine Level</Label>
                      <Select
                        value={config.drm?.widevine_level || 'L1'}
                        onValueChange={(value) =>
                          updateConfig('drm', { widevine_level: value })
                        }
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="L1">L1 (Hardware)</SelectItem>
                          <SelectItem value="L2">L2 (Hardware Crypto)</SelectItem>
                          <SelectItem value="L3">L3 (Software)</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  )}
                </div>
              </CardContent>
            )}
          </Card>

          {/* Display */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Monitor className="h-5 w-5" />
                  <CardTitle>Display Properties</CardTitle>
                </div>
                <Switch
                  checked={config.display?.enabled || false}
                  onCheckedChange={(enabled) => toggleSection('display', enabled)}
                />
              </div>
              <CardDescription>
                Override screen color depth and gamut
              </CardDescription>
            </CardHeader>
            {config.display?.enabled && (
              <CardContent className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label>Color Depth</Label>
                    <Select
                      value={String(config.display?.color_depth || 24)}
                      onValueChange={(value) =>
                        updateConfig('display', { color_depth: parseInt(value) })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="24">24-bit (Standard)</SelectItem>
                        <SelectItem value="30">30-bit (Deep Color)</SelectItem>
                        <SelectItem value="32">32-bit (Alpha)</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>Color Gamut</Label>
                    <Select
                      value={config.display?.color_gamut || 'srgb'}
                      onValueChange={(value) =>
                        updateConfig('display', { color_gamut: value })
                      }
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="srgb">sRGB</SelectItem>
                        <SelectItem value="p3">P3</SelectItem>
                        <SelectItem value="rec2020">Rec. 2020</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
              </CardContent>
            )}
          </Card>
        </TabsContent>

        {/* Presets Tab */}
        <TabsContent value="presets" className="space-y-4">
          {presets && (
            <>
              <Card>
                <CardHeader>
                  <CardTitle>Client Hints Presets</CardTitle>
                  <CardDescription>
                    Pre-configured client hints for different platforms
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                    {presets.client_hints.map((preset: ClientHintsPreset) => (
                      <div
                        key={preset.id}
                        className="p-4 border rounded-lg hover:border-primary cursor-pointer"
                        onClick={() => {
                          updateConfig('client_hints', {
                            enabled: true,
                            platform: preset.sec_ch_ua_platform,
                            platform_version: preset.sec_ch_ua_platform_version,
                            architecture: preset.sec_ch_ua_arch,
                            bitness: preset.sec_ch_ua_bitness,
                            mobile: preset.sec_ch_ua_mobile,
                            sec_ch_ua: preset.sec_ch_ua,
                            sec_ch_ua_full_version_list: preset.sec_ch_ua_full_version_list,
                          });
                        }}
                      >
                        <div className="font-medium">{preset.name}</div>
                        <div className="text-sm text-muted-foreground">
                          {preset.sec_ch_ua_platform} {preset.sec_ch_ua_arch}/{preset.sec_ch_ua_bitness}
                        </div>
                        <Badge variant="outline" className="mt-2">
                          {preset.sec_ch_ua_mobile ? 'Mobile' : 'Desktop'}
                        </Badge>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>WebGPU Presets</CardTitle>
                  <CardDescription>
                    Pre-configured GPU fingerprints
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                    {presets.webgpu.map((preset: WebGPUPreset) => (
                      <div
                        key={preset.id}
                        className="p-4 border rounded-lg hover:border-primary cursor-pointer"
                        onClick={() => {
                          updateConfig('webgpu', {
                            enabled: true,
                            vendor: preset.vendor,
                            architecture: preset.architecture,
                            description: preset.gpu_description || preset.description || preset.name,
                          });
                        }}
                      >
                        <div className="font-medium">{preset.name}</div>
                        <div className="text-sm text-muted-foreground">
                          {preset.vendor}
                        </div>
                        <div className="text-xs text-muted-foreground mt-1">
                          {preset.gpu_description || preset.description}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

// Helper component for feature cards
interface FeatureCardProps {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
  enabled?: boolean;
  onToggle: (enabled: boolean) => void;
}

function FeatureCard({ icon: Icon, title, description, enabled, onToggle }: FeatureCardProps) {
  return (
    <Card className={enabled ? 'border-primary' : ''}>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Icon className="h-5 w-5" />
            <CardTitle className="text-base">{title}</CardTitle>
          </div>
          <Switch checked={enabled || false} onCheckedChange={onToggle} />
        </div>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-muted-foreground">{description}</p>
        <Badge
          variant={enabled ? 'default' : 'secondary'}
          className="mt-2"
        >
          {enabled ? 'Enabled' : 'Disabled'}
        </Badge>
      </CardContent>
    </Card>
  );
}
