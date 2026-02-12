import { useState } from 'react';
import {
  useNativeShimStatus,
  useStartNativeShim,
  useStopNativeShim,
  useNativeShimEndpoints,
  useOSHelperStatus,
  useNetworkAdapters,
  useOSHelperActions,
  useRollbackAction,
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Cpu,
  Play,
  Square,
  RefreshCw,
  CheckCircle,
  XCircle,
  Network,
  Shield,
  History,
  RotateCcw,
  AlertTriangle,
} from 'lucide-react';

export function NativeServicesPage() {
  const [activeTab, setActiveTab] = useState('native-shim');

  const { data: shimStatus, isLoading: shimLoading, refetch: refetchShim } = useNativeShimStatus();
  const { data: shimEndpoints, refetch: refetchEndpoints } = useNativeShimEndpoints();
  const startShim = useStartNativeShim();
  const stopShim = useStopNativeShim();

  const { data: osStatus, isLoading: osLoading, refetch: refetchOS } = useOSHelperStatus();
  const { data: adaptersData, refetch: refetchAdapters } = useNetworkAdapters();
  const { data: actionsData, refetch: refetchActions } = useOSHelperActions({ limit: 20 });
  const rollbackAction = useRollbackAction();

  const handleStartShim = async () => {
    try {
      await startShim.mutateAsync();
    } catch (error) {
      console.error('Failed to start NativeShim:', error);
    }
  };

  const handleStopShim = async () => {
    try {
      await stopShim.mutateAsync();
    } catch (error) {
      console.error('Failed to stop NativeShim:', error);
    }
  };

  const handleRollback = async (actionId: string) => {
    try {
      await rollbackAction.mutateAsync(actionId);
    } catch (error) {
      console.error('Failed to rollback action:', error);
    }
  };

  const adapters = adaptersData?.adapters || [];
  const actions = actionsData?.items || [];
  const endpoints = shimEndpoints?.items || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Native Services</h1>
          <p className="text-muted-foreground">
            Control NativeShim and OS Helper services for network and system-level operations
          </p>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="native-shim">
            <Network className="h-4 w-4 mr-2" />
            NativeShim
          </TabsTrigger>
          <TabsTrigger value="os-helper">
            <Shield className="h-4 w-4 mr-2" />
            OS Helper
          </TabsTrigger>
        </TabsList>

        {/* NativeShim Tab */}
        <TabsContent value="native-shim" className="space-y-6">
          {/* Status Card */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Cpu className="h-5 w-5" />
                    NativeShim Service
                  </CardTitle>
                  <CardDescription>
                    TLS/JA3 fingerprint manipulation and DNS routing proxy
                  </CardDescription>
                </div>
                <Button variant="outline" size="icon" onClick={() => refetchShim()}>
                  <RefreshCw className="h-4 w-4" />
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {shimLoading ? (
                <div className="flex items-center justify-center py-8">
                  <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center gap-4">
                      {shimStatus?.running ? (
                        <CheckCircle className="h-8 w-8 text-green-500" />
                      ) : (
                        <XCircle className="h-8 w-8 text-muted-foreground" />
                      )}
                      <div>
                        <h3 className="font-medium">
                          Status: {shimStatus?.running ? 'Running' : 'Stopped'}
                        </h3>
                        <p className="text-sm text-muted-foreground">
                          {shimStatus?.version ? `Version ${shimStatus.version}` : 'Version unknown'}
                          {shimStatus?.uptime_seconds && ` | Uptime: ${Math.floor(shimStatus.uptime_seconds / 60)}m`}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {shimStatus?.running ? (
                        <Button
                          variant="destructive"
                          onClick={handleStopShim}
                          disabled={stopShim.isPending}
                        >
                          <Square className="h-4 w-4 mr-2" />
                          {stopShim.isPending ? 'Stopping...' : 'Stop'}
                        </Button>
                      ) : (
                        <Button onClick={handleStartShim} disabled={startShim.isPending}>
                          <Play className="h-4 w-4 mr-2" />
                          {startShim.isPending ? 'Starting...' : 'Start'}
                        </Button>
                      )}
                    </div>
                  </div>

                  <div className="grid gap-4 md:grid-cols-3">
                    <div className="p-4 border rounded-lg">
                      <h4 className="text-sm font-medium text-muted-foreground">Port Range</h4>
                      <p className="text-2xl font-bold">
                        {shimStatus?.port_range?.start || 10000}-{shimStatus?.port_range?.end || 10100}
                      </p>
                    </div>
                    <div className="p-4 border rounded-lg">
                      <h4 className="text-sm font-medium text-muted-foreground">Active Endpoints</h4>
                      <p className="text-2xl font-bold">{shimStatus?.active_endpoints || 0}</p>
                    </div>
                    <div className="p-4 border rounded-lg">
                      <h4 className="text-sm font-medium text-muted-foreground">Available Slots</h4>
                      <p className="text-2xl font-bold">
                        {shimStatus?.port_range ? (shimStatus.port_range.end - shimStatus.port_range.start + 1) - (shimStatus.active_endpoints || 0) : 101}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Endpoints Card */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Active Endpoints</CardTitle>
                  <CardDescription>
                    Per-profile proxy endpoints
                  </CardDescription>
                </div>
                <Button variant="outline" size="sm" onClick={() => refetchEndpoints()}>
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Refresh
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {endpoints.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  No active endpoints. Endpoints are created when profiles start.
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Profile ID</TableHead>
                      <TableHead>Port</TableHead>
                      <TableHead>TLS Profile</TableHead>
                      <TableHead>DNS Resolver</TableHead>
                      <TableHead>Created</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {endpoints.map((endpoint) => (
                      <TableRow key={endpoint.profile_id}>
                        <TableCell className="font-mono text-xs">
                          {endpoint.profile_id.slice(0, 8)}...
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline">:{endpoint.port}</Badge>
                        </TableCell>
                        <TableCell>
                          {endpoint.tls_profile_id ? (
                            <Badge variant="secondary">{endpoint.tls_profile_id.slice(0, 8)}...</Badge>
                          ) : (
                            '-'
                          )}
                        </TableCell>
                        <TableCell>
                          {endpoint.dns_resolver_id ? (
                            <Badge variant="secondary">{endpoint.dns_resolver_id.slice(0, 8)}...</Badge>
                          ) : (
                            '-'
                          )}
                        </TableCell>
                        <TableCell>
                          {new Date(endpoint.created_at * 1000).toLocaleTimeString()}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* OS Helper Tab */}
        <TabsContent value="os-helper" className="space-y-6">
          {/* Status Card */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Shield className="h-5 w-5" />
                    OS Helper Service
                  </CardTitle>
                  <CardDescription>
                    System-level operations: MAC spoofing, device name, firewall rules
                  </CardDescription>
                </div>
                <Button variant="outline" size="icon" onClick={() => refetchOS()}>
                  <RefreshCw className="h-4 w-4" />
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {osLoading ? (
                <div className="flex items-center justify-center py-8">
                  <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center gap-4">
                      {osStatus?.available ? (
                        <CheckCircle className="h-8 w-8 text-green-500" />
                      ) : (
                        <XCircle className="h-8 w-8 text-muted-foreground" />
                      )}
                      <div>
                        <h3 className="font-medium">
                          Status: {osStatus?.available ? 'Available' : 'Unavailable'}
                        </h3>
                        <p className="text-sm text-muted-foreground">
                          {osStatus?.version ? `Version ${osStatus.version}` : 'Version unknown'}
                          {osStatus?.os_info && ` | ${osStatus.os_info}`}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {osStatus?.admin_rights ? (
                        <Badge variant="default">
                          <CheckCircle className="h-3 w-3 mr-1" />
                          Admin Rights
                        </Badge>
                      ) : (
                        <Badge variant="destructive">
                          <AlertTriangle className="h-3 w-3 mr-1" />
                          No Admin Rights
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Network Adapters Card */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Network Adapters</CardTitle>
                  <CardDescription>
                    Available network interfaces for MAC spoofing
                  </CardDescription>
                </div>
                <Button variant="outline" size="sm" onClick={() => refetchAdapters()}>
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Refresh
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {adapters.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  No network adapters found or OS Helper unavailable.
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Name</TableHead>
                      <TableHead>MAC Address</TableHead>
                      <TableHead>IP Address</TableHead>
                      <TableHead>Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {adapters.map((adapter) => (
                      <TableRow key={adapter.name}>
                        <TableCell>
                          <div>
                            <div className="font-medium">{adapter.name}</div>
                            <div className="text-xs text-muted-foreground">{adapter.description}</div>
                          </div>
                        </TableCell>
                        <TableCell className="font-mono text-xs">
                          {adapter.mac_address}
                        </TableCell>
                        <TableCell className="font-mono text-xs">
                          {adapter.ip_address || '-'}
                        </TableCell>
                        <TableCell>
                          <Badge variant={adapter.status === 'Up' ? 'default' : 'secondary'}>
                            {adapter.status}
                          </Badge>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>

          {/* Actions History Card */}
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <History className="h-5 w-5" />
                    Actions History
                  </CardTitle>
                  <CardDescription>
                    Recent OS Helper operations with rollback capability
                  </CardDescription>
                </div>
                <Button variant="outline" size="sm" onClick={() => refetchActions()}>
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Refresh
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {actions.length === 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                  No actions recorded yet.
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Type</TableHead>
                      <TableHead>Profile</TableHead>
                      <TableHead>Change</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Time</TableHead>
                      <TableHead></TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {actions.map((action) => (
                      <TableRow key={action.id}>
                        <TableCell>
                          <Badge variant="outline">{action.action_type}</Badge>
                        </TableCell>
                        <TableCell className="font-mono text-xs">
                          {action.profile_id ? action.profile_id.slice(0, 8) + '...' : '-'}
                        </TableCell>
                        <TableCell className="text-xs">
                          <div>
                            <span className="text-muted-foreground">From:</span> {action.original_value}
                          </div>
                          <div>
                            <span className="text-muted-foreground">To:</span> {action.new_value}
                          </div>
                        </TableCell>
                        <TableCell>
                          <Badge
                            variant={
                              action.status === 'applied'
                                ? 'default'
                                : action.status === 'rolled_back'
                                ? 'secondary'
                                : 'destructive'
                            }
                          >
                            {action.status}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-xs">
                          {new Date(action.created_at * 1000).toLocaleString()}
                        </TableCell>
                        <TableCell>
                          {action.status === 'applied' && !action.rolled_back_at && (
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleRollback(action.id)}
                              disabled={rollbackAction.isPending}
                            >
                              <RotateCcw className="h-4 w-4" />
                            </Button>
                          )}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
