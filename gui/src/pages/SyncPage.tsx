import { useState } from 'react';
import {
  Cloud,
  Lock,
  Monitor,
  RefreshCw,
  LogIn,
  LogOut,
  UserPlus,
  Smartphone,
  Laptop,
  Trash2,
  Upload,
  Download,
  CheckCircle,
  AlertCircle,
  Loader2,
} from 'lucide-react';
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
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Separator } from '@/components/ui/separator';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  useSyncUser,
  useSyncLogin,
  useSyncLogout,
  useSyncRegister,
  useSyncDevices,
  useRegisterDevice,
  useRevokeDevice,
  useSyncStatus,
  useSyncPush,
  useSyncPull,
  syncAuthState,
  type SyncDevice,
} from '@/lib/api';

function LoginForm({ onSuccess }: { onSuccess: () => void }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const login = useSyncLogin();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await login.mutateAsync({ email, password });
      onSuccess();
    } catch (err) {
      setError('Invalid email or password');
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          placeholder="your@email.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoComplete="email"
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor="password">Password</Label>
        <Input
          id="password"
          type="password"
          placeholder="Enter password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          minLength={8}
          autoComplete="current-password"
        />
      </div>
      {error && (
        <p className="text-sm text-destructive flex items-center gap-1">
          <AlertCircle className="h-4 w-4" />
          {error}
        </p>
      )}
      <Button type="submit" className="w-full" disabled={login.isPending}>
        {login.isPending ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Signing in...
          </>
        ) : (
          <>
            <LogIn className="mr-2 h-4 w-4" />
            Sign In
          </>
        )}
      </Button>
    </form>
  );
}

function RegisterForm({ onSuccess }: { onSuccess: () => void }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const register = useSyncRegister();
  const login = useSyncLogin();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    try {
      await register.mutateAsync({ email, password });
      // Auto-login after registration
      await login.mutateAsync({ email, password });
      onSuccess();
    } catch (err: any) {
      // Extract actual error message from API response
      const errorMessage = err?.response?.data?.detail
        || err?.message
        || 'Registration failed. Please check if the sync server is running.';
      setError(errorMessage);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="reg-email">Email</Label>
        <Input
          id="reg-email"
          type="email"
          placeholder="your@email.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoComplete="email"
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor="reg-password">Password</Label>
        <Input
          id="reg-password"
          type="password"
          placeholder="Minimum 8 characters"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          minLength={8}
          autoComplete="new-password"
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor="confirm-password">Confirm Password</Label>
        <Input
          id="confirm-password"
          type="password"
          placeholder="Confirm password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          required
          minLength={8}
          autoComplete="new-password"
        />
      </div>
      {error && (
        <p className="text-sm text-destructive flex items-center gap-1">
          <AlertCircle className="h-4 w-4" />
          {error}
        </p>
      )}
      <Button
        type="submit"
        className="w-full"
        disabled={register.isPending || login.isPending}
      >
        {register.isPending || login.isPending ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Creating account...
          </>
        ) : (
          <>
            <UserPlus className="mr-2 h-4 w-4" />
            Create Account
          </>
        )}
      </Button>
    </form>
  );
}

function DeviceCard({
  device,
  isCurrentDevice,
  onRevoke,
}: {
  device: SyncDevice;
  isCurrentDevice: boolean;
  onRevoke: () => void;
}) {
  const DeviceIcon = device.device_type === 'mobile' ? Smartphone : Laptop;

  return (
    <div className="flex items-center justify-between p-4 border rounded-lg">
      <div className="flex items-center gap-3">
        <DeviceIcon className="h-8 w-8 text-muted-foreground" />
        <div>
          <p className="font-medium flex items-center gap-2">
            {device.device_name}
            {isCurrentDevice && (
              <Badge variant="secondary" className="text-xs">
                This device
              </Badge>
            )}
          </p>
          <p className="text-sm text-muted-foreground">
            {device.os_info || device.device_type}
          </p>
          <p className="text-xs text-muted-foreground">
            Last sync:{' '}
            {device.last_sync
              ? new Date(device.last_sync).toLocaleString()
              : 'Never'}
          </p>
        </div>
      </div>
      {!isCurrentDevice && (
        <Button variant="ghost" size="icon" onClick={onRevoke}>
          <Trash2 className="h-4 w-4 text-destructive" />
        </Button>
      )}
    </div>
  );
}

function AuthenticatedView() {
  const { data: user } = useSyncUser();
  const { data: devices = [] } = useSyncDevices();
  const logout = useSyncLogout();
  const registerDevice = useRegisterDevice();
  const revokeDevice = useRevokeDevice();
  const currentDeviceId = syncAuthState.getDeviceId();
  const { data: syncStatus } = useSyncStatus(currentDeviceId);
  const syncPush = useSyncPush();
  const syncPull = useSyncPull();

  const [showRegisterDevice, setShowRegisterDevice] = useState(!currentDeviceId);
  const [deviceName, setDeviceName] = useState('');
  const [revokeDialogOpen, setRevokeDialogOpen] = useState(false);
  const [deviceToRevoke, setDeviceToRevoke] = useState<string | null>(null);

  const handleRegisterDevice = async () => {
    if (!deviceName.trim()) return;
    try {
      await registerDevice.mutateAsync({
        device_name: deviceName,
        device_type: 'desktop',
        os_info: navigator.userAgent.includes('Windows')
          ? 'Windows'
          : navigator.userAgent.includes('Mac')
          ? 'macOS'
          : 'Linux',
      });
      setShowRegisterDevice(false);
      setDeviceName('');
    } catch (err) {
      console.error('Failed to register device:', err);
    }
  };

  const handleRevokeDevice = async () => {
    if (!deviceToRevoke) return;
    try {
      await revokeDevice.mutateAsync(deviceToRevoke);
      setRevokeDialogOpen(false);
      setDeviceToRevoke(null);
    } catch (err) {
      console.error('Failed to revoke device:', err);
    }
  };

  const handleSync = async (direction: 'push' | 'pull') => {
    try {
      if (direction === 'push') {
        await syncPush.mutateAsync();
      } else {
        await syncPull.mutateAsync();
      }
    } catch (err) {
      console.error('Sync failed:', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* User Info */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Cloud className="h-5 w-5" />
                Cloud Sync
              </CardTitle>
              <CardDescription>
                Signed in as {user?.email}
              </CardDescription>
            </div>
            <Button variant="outline" onClick={() => logout.mutate()}>
              <LogOut className="mr-2 h-4 w-4" />
              Sign Out
            </Button>
          </div>
        </CardHeader>
      </Card>

      {/* Register Device Dialog */}
      {showRegisterDevice && (
        <Card className="border-dashed border-2">
          <CardHeader>
            <CardTitle className="text-base">Register This Device</CardTitle>
            <CardDescription>
              Register this device to enable syncing
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex gap-2">
              <Input
                placeholder="Device name (e.g., Work Laptop)"
                value={deviceName}
                onChange={(e) => setDeviceName(e.target.value)}
              />
              <Button
                onClick={handleRegisterDevice}
                disabled={!deviceName.trim() || registerDevice.isPending}
              >
                {registerDevice.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  'Register'
                )}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Sync Status & Actions */}
      {currentDeviceId && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <RefreshCw className="h-4 w-4" />
              Sync Status
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-3 gap-4 mb-4">
              <div className="text-center p-3 bg-muted rounded-lg">
                <p className="text-2xl font-bold">
                  {syncStatus?.total_items ?? '-'}
                </p>
                <p className="text-xs text-muted-foreground">Synced Items</p>
              </div>
              <div className="text-center p-3 bg-muted rounded-lg">
                <p className="text-2xl font-bold">
                  {syncStatus?.pending_changes ?? '-'}
                </p>
                <p className="text-xs text-muted-foreground">Pending</p>
              </div>
              <div className="text-center p-3 bg-muted rounded-lg">
                <p className="text-sm font-medium">
                  {syncStatus?.last_sync
                    ? new Date(syncStatus.last_sync).toLocaleTimeString()
                    : 'Never'}
                </p>
                <p className="text-xs text-muted-foreground">Last Sync</p>
              </div>
            </div>
            <div className="flex gap-2">
              <Button
                className="flex-1"
                variant="outline"
                onClick={() => handleSync('push')}
                disabled={syncPush.isPending}
              >
                {syncPush.isPending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Upload className="mr-2 h-4 w-4" />
                )}
                Push Changes
              </Button>
              <Button
                className="flex-1"
                variant="outline"
                onClick={() => handleSync('pull')}
                disabled={syncPull.isPending}
              >
                {syncPull.isPending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Download className="mr-2 h-4 w-4" />
                )}
                Pull Changes
              </Button>
            </div>
            {(syncPush.isSuccess || syncPull.isSuccess) && (
              <p className="text-sm text-green-600 mt-2 flex items-center gap-1">
                <CheckCircle className="h-4 w-4" />
                Sync completed successfully
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {/* Devices */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Monitor className="h-4 w-4" />
            Registered Devices ({devices.length})
          </CardTitle>
          <CardDescription>
            Devices connected to your sync account
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {devices.length === 0 ? (
            <p className="text-sm text-muted-foreground text-center py-4">
              No devices registered yet
            </p>
          ) : (
            devices.map((device) => (
              <DeviceCard
                key={device.device_id}
                device={device}
                isCurrentDevice={device.device_id === currentDeviceId}
                onRevoke={() => {
                  setDeviceToRevoke(device.device_id);
                  setRevokeDialogOpen(true);
                }}
              />
            ))
          )}
        </CardContent>
      </Card>

      {/* What Syncs */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">What Gets Synced</CardTitle>
        </CardHeader>
        <CardContent>
          <ul className="space-y-2 text-sm">
            <li className="flex items-center gap-2">
              <CheckCircle className="h-4 w-4 text-green-500" />
              Profile configurations (name, group, tags)
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle className="h-4 w-4 text-green-500" />
              Browser settings (viewport, locale, timezone)
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle className="h-4 w-4 text-green-500" />
              Proxy configurations
            </li>
            <li className="flex items-center gap-2">
              <CheckCircle className="h-4 w-4 text-green-500" />
              Anti-detection policies
            </li>
            <li className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-muted-foreground" />
              <span className="text-muted-foreground">
                Browser data (cookies, sessions) - End-to-end encrypted
              </span>
            </li>
          </ul>
        </CardContent>
      </Card>

      {/* Revoke Device Dialog */}
      <Dialog open={revokeDialogOpen} onOpenChange={setRevokeDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Revoke Device</DialogTitle>
            <DialogDescription>
              This will remove the device from your sync account. The device
              will no longer be able to sync data.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setRevokeDialogOpen(false)}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleRevokeDevice}
              disabled={revokeDevice.isPending}
            >
              {revokeDevice.isPending ? 'Revoking...' : 'Revoke Device'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function UnauthenticatedView() {
  const [activeTab, setActiveTab] = useState('login');

  return (
    <div className="max-w-md mx-auto space-y-6">
      <Card>
        <CardHeader className="text-center">
          <div className="mx-auto w-12 h-12 bg-primary/10 rounded-full flex items-center justify-center mb-2">
            <Cloud className="h-6 w-6 text-primary" />
          </div>
          <CardTitle>Cloud Sync</CardTitle>
          <CardDescription>
            Sync your profiles across multiple devices with end-to-end
            encryption
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="login">Sign In</TabsTrigger>
              <TabsTrigger value="register">Create Account</TabsTrigger>
            </TabsList>
            <TabsContent value="login" className="mt-4">
              <LoginForm onSuccess={() => {}} />
            </TabsContent>
            <TabsContent value="register" className="mt-4">
              <RegisterForm onSuccess={() => setActiveTab('login')} />
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>

      <Separator />

      {/* Features Preview */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <RefreshCw className="h-4 w-4" />
              Real-time Sync
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-muted-foreground">
              Automatic synchronization across all your devices
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Lock className="h-4 w-4" />
              E2E Encryption
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-muted-foreground">
              Your data is encrypted before leaving your device
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Monitor className="h-4 w-4" />
              Multi-Device
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-muted-foreground">
              Use Super Browser on multiple computers
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <CheckCircle className="h-4 w-4" />
              Conflict Resolution
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-xs text-muted-foreground">
              Smart handling of offline edits
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export function SyncPage() {
  const { data: user, isLoading } = useSyncUser();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return user ? <AuthenticatedView /> : <UnauthenticatedView />;
}
