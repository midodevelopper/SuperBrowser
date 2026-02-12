import { useEffect, useMemo, useState } from 'react';
import {
  useAdvancedDefaults,
  useValidateAdvancedConfig,
  type AdvancedFeaturesConfig,
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Switch } from '@/components/ui/switch';
import { AlertTriangle, CheckCircle, Info, RefreshCw } from 'lucide-react';

type AdvancedSettingsPanelProps = {
  config: AdvancedFeaturesConfig;
  onChange: (next: AdvancedFeaturesConfig) => void;
};

type Section = {
  key: keyof AdvancedFeaturesConfig;
  title: string;
  description: string;
};

const SECTIONS: Section[] = [
  { key: 'automation', title: 'Automation Masking', description: 'Hide webdriver and automation markers.' },
  { key: 'client_hints', title: 'Client Hints', description: 'Override navigator.userAgentData values.' },
  { key: 'webgpu', title: 'WebGPU', description: 'Spoof GPU adapter information.' },
  { key: 'port_scan_protection', title: 'Port Scan Protection', description: 'Block localhost/private probes.' },
  { key: 'battery', title: 'Battery API', description: 'Spoof battery status.' },
  { key: 'network_info', title: 'Network Info', description: 'Override navigator.connection.' },
  { key: 'sensors', title: 'Device Sensors', description: 'Block or spoof sensor APIs.' },
  { key: 'preferences', title: 'Preferences', description: 'Override prefers-* media queries.' },
  { key: 'permissions', title: 'Permissions', description: 'Override navigator.permissions.' },
  { key: 'speech_synthesis', title: 'Speech Synthesis', description: 'Control speechSynthesis.getVoices().' },
  { key: 'drm', title: 'DRM/EME', description: 'Spoof Widevine/PlayReady/FairPlay.' },
  { key: 'privacy_mode', title: 'Privacy Mode', description: 'Hide incognito detection signals.' },
  { key: 'display', title: 'Display', description: 'Override screen color/pixel depth.' },
  { key: 'hardware_noise', title: 'Hardware Noise', description: 'Unified noise controls.' },
  { key: 'media_codecs', title: 'Media Codecs', description: 'Control canPlayType() results.' },
  { key: 'keyboard_layout', title: 'Keyboard Layout', description: 'Override navigator.keyboard layout.' },
];

export function AdvancedSettingsPanel({ config, onChange }: AdvancedSettingsPanelProps) {
  const [rawJson, setRawJson] = useState('');
  const [jsonError, setJsonError] = useState<string | null>(null);
  const defaultsQuery = useAdvancedDefaults();
  const validateConfig = useValidateAdvancedConfig();

  const safeConfig = config || {};

  useEffect(() => {
    setRawJson(JSON.stringify(safeConfig, null, 2));
  }, [safeConfig]);

  const updateSection = (section: keyof AdvancedFeaturesConfig, enabled: boolean) => {
    onChange({
      ...safeConfig,
      [section]: {
        ...(safeConfig[section] as Record<string, unknown> || {}),
        enabled,
      },
    });
  };

  const handleLoadDefaults = () => {
    if (defaultsQuery.data) {
      onChange(defaultsQuery.data);
    }
  };

  const handleValidate = async () => {
    try {
      await validateConfig.mutateAsync(safeConfig);
    } catch {
      // Validation errors are shown in the response card
    }
  };

  const handleApplyJson = () => {
    try {
      const parsed = JSON.parse(rawJson);
      if (parsed && typeof parsed === 'object') {
        onChange(parsed as AdvancedFeaturesConfig);
        setJsonError(null);
      } else {
        setJsonError('JSON must be an object.');
      }
    } catch (err) {
      setJsonError((err as Error).message);
    }
  };

  const sectionCards = useMemo(() => SECTIONS.map((section) => (
    <Card key={section.key}>
      <CardHeader className="py-3">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base">{section.title}</CardTitle>
            <CardDescription>{section.description}</CardDescription>
          </div>
          <Switch
            checked={(safeConfig[section.key] as { enabled?: boolean } | undefined)?.enabled ?? false}
            onCheckedChange={(value) => updateSection(section.key, value)}
          />
        </div>
      </CardHeader>
    </Card>
  )), [safeConfig]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">Advanced Features</h2>
          <p className="text-sm text-muted-foreground">
            Enable advanced anti-detection features and edit full JSON below.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={handleLoadDefaults} disabled={defaultsQuery.isLoading}>
            <RefreshCw className="mr-2 h-4 w-4" />
            Load Defaults
          </Button>
          <Button onClick={handleValidate} disabled={validateConfig.isPending}>
            {validateConfig.isPending ? 'Validating...' : 'Validate'}
          </Button>
        </div>
      </div>

      {validateConfig.data && (
        <Card className={validateConfig.data.valid ? 'border-green-500' : 'border-red-500'}>
          <CardHeader className="py-3">
            <div className="flex items-center gap-2">
              {validateConfig.data.valid ? (
                <CheckCircle className="h-5 w-5 text-green-500" />
              ) : (
                <AlertTriangle className="h-5 w-5 text-red-500" />
              )}
              <CardTitle className="text-base">
                {validateConfig.data.valid ? 'Configuration Valid' : 'Validation Issues'}
              </CardTitle>
            </div>
          </CardHeader>
          {(validateConfig.data.errors || validateConfig.data.warnings) && (
            <CardContent className="py-2 space-y-1">
              {validateConfig.data.errors?.map((error, i) => (
                <div key={i} className="text-sm text-red-500 flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4" /> {error}
                </div>
              ))}
              {validateConfig.data.warnings?.map((warning, i) => (
                <div key={i} className="text-sm text-yellow-600 flex items-center gap-2">
                  <Info className="h-4 w-4" /> {warning}
                </div>
              ))}
            </CardContent>
          )}
        </Card>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {sectionCards}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Advanced Config JSON</CardTitle>
          <CardDescription>Edit full advanced configuration (stored under config.advanced).</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <Textarea
            value={rawJson}
            onChange={(e) => setRawJson(e.target.value)}
            className="min-h-[260px] font-mono text-xs"
          />
          {jsonError && (
            <p className="text-xs text-red-500">{jsonError}</p>
          )}
          <div className="flex items-center justify-end gap-2">
            <Button variant="outline" onClick={() => setRawJson(JSON.stringify(safeConfig, null, 2))}>
              Reset
            </Button>
            <Button onClick={handleApplyJson}>Apply JSON</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
