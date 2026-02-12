import { useState } from 'react';
import {
  useLogs,
  useAuditEvents,
  useRunInstances,
  useCleanupStaleRuns,
  useBrowserLogsByRun,
  useBrowserLogsSummary,
  useCleanupBrowserLogs,
  useGUILogs,
  useGUILogsSummary,
  useCleanupGUILogs,
  useClearGUILogs,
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
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  FileText,
  Search,
  RefreshCw,
  AlertCircle,
  Info,
  AlertTriangle,
  Bug,
  History,
  Filter,
  Download,
  Play,
  Trash2,
  Activity,
  Globe,
  Terminal,
  Network,
  ArrowRight,
  ArrowLeft,
  CheckCircle,
  XCircle,
  Monitor,
} from 'lucide-react';
import { useToast } from '@/hooks/use-toast';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export function LogsPage() {
  const [activeTab, setActiveTab] = useState('logs');

  // Logs filters
  const [logLevel, setLogLevel] = useState<string>('');
  const [logService, setLogService] = useState('');
  const [logProfileId, setLogProfileId] = useState('');
  const [logRunId, setLogRunId] = useState('');
  const [logTextSearch, setLogTextSearch] = useState('');

  // Audit filters
  const [auditEventType, setAuditEventType] = useState('');
  const [auditActor, setAuditActor] = useState('');
  const [auditProfileId, setAuditProfileId] = useState('');

  // Run instances filters
  const [runStatus, setRunStatus] = useState('');
  const [runProfileId, setRunProfileId] = useState('');

  // Browser logs filters
  const [browserRunId, setBrowserRunId] = useState('');
  const [browserLogType, setBrowserLogType] = useState('');
  const [browserLogLevel, setBrowserLogLevel] = useState('');

  // GUI logs filters
  const [guiLogLevel, setGuiLogLevel] = useState('');
  const [guiLogSource, setGuiLogSource] = useState('');
  const [guiLogSearch, setGuiLogSearch] = useState('');

  const {
    data: logsData,
    isLoading: logsLoading,
    refetch: refetchLogs,
  } = useLogs({
    level: logLevel || undefined,
    service: logService || undefined,
    profile_id: logProfileId || undefined,
    run_id: logRunId || undefined,
    text_search: logTextSearch || undefined,
    limit: 100,
  });

  const {
    data: auditData,
    isLoading: auditLoading,
    refetch: refetchAudit,
  } = useAuditEvents({
    event_type: auditEventType || undefined,
    actor: auditActor || undefined,
    profile_id: auditProfileId || undefined,
    limit: 100,
  });

  const {
    data: runsData,
    isLoading: runsLoading,
    refetch: refetchRuns,
  } = useRunInstances({
    status: runStatus || undefined,
    profile_id: runProfileId || undefined,
    limit: 100,
  });

  const {
    data: browserLogsData,
    isLoading: browserLogsLoading,
    refetch: refetchBrowserLogs,
  } = useBrowserLogsByRun(
    browserRunId,
    {
      log_type: browserLogType || undefined,
      level: browserLogLevel || undefined,
      limit: 500,
    },
    { enabled: !!browserRunId }
  );

  const { data: browserLogsSummary } = useBrowserLogsSummary(browserRunId, {
    enabled: !!browserRunId,
  });

  // GUI logs queries
  const {
    data: guiLogsData,
    isLoading: guiLogsLoading,
    refetch: refetchGUILogs,
  } = useGUILogs({
    level: guiLogLevel || undefined,
    source: guiLogSource || undefined,
    text_search: guiLogSearch || undefined,
    limit: 200,
  });

  const { data: guiLogsSummary, refetch: refetchGUILogsSummary } = useGUILogsSummary();

  const cleanupGUILogsMutation = useCleanupGUILogs();
  const clearGUILogsMutation = useClearGUILogs();

  const cleanupMutation = useCleanupStaleRuns();
  const cleanupBrowserLogsMutation = useCleanupBrowserLogs();
  const { toast } = useToast();

  const logs = logsData?.logs || [];
  const auditEvents = auditData?.events || [];
  const runInstances = runsData?.instances || [];
  const browserLogs = browserLogsData?.logs || [];
  const guiLogs = guiLogsData?.logs || [];

  const getLevelIcon = (level: string) => {
    switch (level?.toLowerCase()) {
      case 'error':
        return <AlertCircle className="h-4 w-4 text-destructive" />;
      case 'warning':
      case 'warn':
        return <AlertTriangle className="h-4 w-4 text-yellow-500" />;
      case 'info':
        return <Info className="h-4 w-4 text-blue-500" />;
      case 'debug':
        return <Bug className="h-4 w-4 text-muted-foreground" />;
      default:
        return <FileText className="h-4 w-4" />;
    }
  };

  const getLevelBadge = (level: string) => {
    const variants: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
      error: 'destructive',
      warning: 'default',
      warn: 'default',
      info: 'secondary',
      debug: 'outline',
      log: 'outline',
    };
    return <Badge variant={variants[level?.toLowerCase()] || 'outline'}>{level}</Badge>;
  };

  const getStatusBadge = (status: string) => {
    const variants: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
      RUNNING: 'default',
      STARTING: 'secondary',
      STOPPED: 'outline',
      FAILED: 'destructive',
    };
    return <Badge variant={variants[status] || 'outline'}>{status}</Badge>;
  };

  const getLogTypeIcon = (logType: string) => {
    switch (logType) {
      case 'console':
        return <Terminal className="h-4 w-4" />;
      case 'request':
        return <ArrowRight className="h-4 w-4 text-blue-500" />;
      case 'response':
        return <ArrowLeft className="h-4 w-4 text-green-500" />;
      case 'error':
        return <XCircle className="h-4 w-4 text-destructive" />;
      case 'navigation':
        return <Globe className="h-4 w-4 text-purple-500" />;
      case 'network':
        return <Network className="h-4 w-4" />;
      default:
        return <FileText className="h-4 w-4" />;
    }
  };

  const getStatusCodeBadge = (statusCode: number | null) => {
    if (!statusCode) return null;
    const variant = statusCode >= 400 ? 'destructive' : statusCode >= 300 ? 'default' : 'secondary';
    return <Badge variant={variant}>{statusCode}</Badge>;
  };

  const formatBytes = (bytes: number | null) => {
    if (!bytes) return '-';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const clearLogFilters = () => {
    setLogLevel('');
    setLogService('');
    setLogProfileId('');
    setLogRunId('');
    setLogTextSearch('');
  };

  const clearAuditFilters = () => {
    setAuditEventType('');
    setAuditActor('');
    setAuditProfileId('');
  };

  const clearRunFilters = () => {
    setRunStatus('');
    setRunProfileId('');
  };

  const clearBrowserFilters = () => {
    setBrowserLogType('');
    setBrowserLogLevel('');
  };

  const clearGUIFilters = () => {
    setGuiLogLevel('');
    setGuiLogSource('');
    setGuiLogSearch('');
  };

  const handleCleanupGUILogs = async () => {
    try {
      const result = await cleanupGUILogsMutation.mutateAsync({ retention_days: 7 });
      toast({
        title: 'Cleanup Complete',
        description: result.message,
      });
      refetchGUILogs();
      refetchGUILogsSummary();
    } catch {
      toast({
        title: 'Cleanup Failed',
        description: 'Failed to cleanup GUI logs',
        variant: 'destructive',
      });
    }
  };

  const handleClearGUILogs = async () => {
    try {
      const result = await clearGUILogsMutation.mutateAsync();
      toast({
        title: 'Logs Cleared',
        description: result.message,
      });
      refetchGUILogs();
      refetchGUILogsSummary();
    } catch {
      toast({
        title: 'Clear Failed',
        description: 'Failed to clear GUI logs',
        variant: 'destructive',
      });
    }
  };

  const getGUISourceIcon = (source: string) => {
    switch (source) {
      case 'console':
        return <Terminal className="h-4 w-4" />;
      case 'network':
        return <Network className="h-4 w-4" />;
      case 'error':
        return <XCircle className="h-4 w-4 text-destructive" />;
      case 'unhandledrejection':
        return <AlertCircle className="h-4 w-4 text-destructive" />;
      case 'csp':
        return <AlertTriangle className="h-4 w-4 text-yellow-500" />;
      default:
        return <FileText className="h-4 w-4" />;
    }
  };

  const handleExportLogs = async (format: 'csv' | 'jsonl') => {
    const params = new URLSearchParams();
    params.append('format', format);
    if (logLevel) params.append('level', logLevel);
    if (logService) params.append('service', logService);
    if (logProfileId) params.append('profile_id', logProfileId);
    if (logRunId) params.append('run_id', logRunId);
    if (logTextSearch) params.append('text_search', logTextSearch);

    window.open(`${API_BASE}/logs/export?${params.toString()}`, '_blank');
  };

  const handleExportAudit = async (format: 'csv' | 'jsonl') => {
    const params = new URLSearchParams();
    params.append('format', format);
    if (auditEventType) params.append('event_type', auditEventType);
    if (auditActor) params.append('actor', auditActor);
    if (auditProfileId) params.append('profile_id', auditProfileId);

    window.open(`${API_BASE}/audit/export?${params.toString()}`, '_blank');
  };

  const handleExportRuns = async (format: 'csv' | 'jsonl') => {
    const params = new URLSearchParams();
    params.append('format', format);
    if (runStatus) params.append('status', runStatus);
    if (runProfileId) params.append('profile_id', runProfileId);

    window.open(`${API_BASE}/runs/export?${params.toString()}`, '_blank');
  };

  const handleExportBrowserLogs = async (format: 'csv' | 'jsonl') => {
    if (!browserRunId) return;
    const params = new URLSearchParams();
    params.append('format', format);
    if (browserLogType) params.append('log_type', browserLogType);
    if (browserLogLevel) params.append('level', browserLogLevel);

    window.open(`${API_BASE}/browser-logs/run/${browserRunId}/export?${params.toString()}`, '_blank');
  };

  const handleCleanupStaleRuns = async () => {
    try {
      const result = await cleanupMutation.mutateAsync({ stale_threshold_hours: 1 });
      toast({
        title: 'Cleanup Complete',
        description: result.message,
      });
      refetchRuns();
    } catch {
      toast({
        title: 'Cleanup Failed',
        description: 'Failed to cleanup stale runs',
        variant: 'destructive',
      });
    }
  };

  const handleCleanupBrowserLogs = async () => {
    try {
      const result = await cleanupBrowserLogsMutation.mutateAsync({ retention_days: 7 });
      toast({
        title: 'Cleanup Complete',
        description: result.message,
      });
      refetchBrowserLogs();
    } catch {
      toast({
        title: 'Cleanup Failed',
        description: 'Failed to cleanup browser logs',
        variant: 'destructive',
      });
    }
  };

  const formatDuration = (startTs: number | null, endTs: number | null): string => {
    if (!startTs) return '-';
    const end = endTs || Math.floor(Date.now() / 1000);
    const duration = end - startTs;
    if (duration < 60) return `${duration}s`;
    if (duration < 3600) return `${Math.floor(duration / 60)}m ${duration % 60}s`;
    return `${Math.floor(duration / 3600)}h ${Math.floor((duration % 3600) / 60)}m`;
  };

  // Select a run for browser logs viewing
  const handleSelectRunForBrowserLogs = (runId: string) => {
    setBrowserRunId(runId);
    setActiveTab('browser');
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Logs & Audit</h1>
          <p className="text-muted-foreground">
            View engine logs, audit trail, browser sessions, DevTools logs, and GUI frontend logs
          </p>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="logs">
            <FileText className="h-4 w-4 mr-2" />
            Engine Logs
          </TabsTrigger>
          <TabsTrigger value="audit">
            <History className="h-4 w-4 mr-2" />
            Audit Trail
          </TabsTrigger>
          <TabsTrigger value="runs">
            <Activity className="h-4 w-4 mr-2" />
            Run Instances
          </TabsTrigger>
          <TabsTrigger value="browser">
            <Terminal className="h-4 w-4 mr-2" />
            Browser Logs
          </TabsTrigger>
          <TabsTrigger value="gui">
            <Monitor className="h-4 w-4 mr-2" />
            GUI Logs
          </TabsTrigger>
        </TabsList>

        {/* Engine Logs Tab */}
        <TabsContent value="logs" className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <Filter className="h-5 w-5" />
                  Filters
                </CardTitle>
                <div className="flex items-center gap-2">
                  <Button variant="outline" size="sm" onClick={clearLogFilters}>
                    Clear
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => handleExportLogs('csv')}>
                    <Download className="h-4 w-4 mr-2" />
                    CSV
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => handleExportLogs('jsonl')}>
                    <Download className="h-4 w-4 mr-2" />
                    JSONL
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => refetchLogs()}>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Refresh
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-6">
                <div className="grid gap-2">
                  <Label htmlFor="log-level">Level</Label>
                  <Select value={logLevel} onValueChange={setLogLevel}>
                    <SelectTrigger id="log-level">
                      <SelectValue placeholder="All levels" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">All levels</SelectItem>
                      <SelectItem value="error">Error</SelectItem>
                      <SelectItem value="warning">Warning</SelectItem>
                      <SelectItem value="info">Info</SelectItem>
                      <SelectItem value="debug">Debug</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="log-service">Service</Label>
                  <Input
                    id="log-service"
                    name="log-service"
                    placeholder="Filter by service..."
                    value={logService}
                    onChange={(e) => setLogService(e.target.value)}
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="log-profile-id">Profile ID</Label>
                  <Input
                    id="log-profile-id"
                    name="log-profile-id"
                    placeholder="Filter by profile..."
                    value={logProfileId}
                    onChange={(e) => setLogProfileId(e.target.value)}
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="log-run-id">Run ID</Label>
                  <Input
                    id="log-run-id"
                    name="log-run-id"
                    placeholder="Filter by run..."
                    value={logRunId}
                    onChange={(e) => setLogRunId(e.target.value)}
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="log-text-search">Search</Label>
                  <Input
                    id="log-text-search"
                    name="log-text-search"
                    placeholder="Text search..."
                    value={logTextSearch}
                    onChange={(e) => setLogTextSearch(e.target.value)}
                  />
                </div>
                <div className="flex items-end">
                  <Button onClick={() => refetchLogs()} className="w-full">
                    <Search className="h-4 w-4 mr-2" />
                    Search
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Log Entries</CardTitle>
              <CardDescription>
                {logsData?.total || 0} total entries
                {logsData?.has_more && ' (more available)'}
                {logsData?.parsed_lines !== undefined && (
                  <span className="ml-2 text-xs">
                    • {logsData.parsed_lines} parsed
                    {(logsData.invalid_lines ?? 0) > 0 && `, ${logsData.invalid_lines} invalid`}
                  </span>
                )}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {logsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : logs.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <FileText className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium">No logs found</h3>
                  <p className="text-muted-foreground">
                    Try adjusting your filters or check back later
                  </p>
                </div>
              ) : (
                <div className="max-h-[600px] overflow-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-[180px]">Timestamp</TableHead>
                        <TableHead className="w-[100px]">Level</TableHead>
                        <TableHead className="w-[120px]">Service</TableHead>
                        <TableHead>Message</TableHead>
                        <TableHead className="w-[100px]">Profile</TableHead>
                        <TableHead className="w-[100px]">Run</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {logs.map((log, index) => (
                        <TableRow key={`${log.ts}-${index}`}>
                          <TableCell className="font-mono text-xs">
                            {new Date(log.ts * 1000).toLocaleString()}
                          </TableCell>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              {getLevelIcon(log.level)}
                              {getLevelBadge(log.level)}
                            </div>
                          </TableCell>
                          <TableCell>
                            <Badge variant="outline">{log.service}</Badge>
                          </TableCell>
                          <TableCell className="max-w-md">
                            <div className="truncate" title={log.msg}>
                              {log.msg}
                            </div>
                            {log.event && (
                              <div className="text-xs text-muted-foreground">
                                Event: {log.event}
                              </div>
                            )}
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {log.profile_id ? log.profile_id.slice(0, 8) + '...' : '-'}
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {log.run_id ? log.run_id.slice(0, 8) + '...' : '-'}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Audit Trail Tab */}
        <TabsContent value="audit" className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <Filter className="h-5 w-5" />
                  Filters
                </CardTitle>
                <div className="flex items-center gap-2">
                  <Button variant="outline" size="sm" onClick={clearAuditFilters}>
                    Clear
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => handleExportAudit('csv')}>
                    <Download className="h-4 w-4 mr-2" />
                    CSV
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => handleExportAudit('jsonl')}>
                    <Download className="h-4 w-4 mr-2" />
                    JSONL
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => refetchAudit()}>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Refresh
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-4">
                <div className="grid gap-2">
                  <Label htmlFor="audit-event-type">Event Type</Label>
                  <Input
                    id="audit-event-type"
                    name="audit-event-type"
                    placeholder="e.g., profile.start"
                    value={auditEventType}
                    onChange={(e) => setAuditEventType(e.target.value)}
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="audit-actor">Actor</Label>
                  <Select value={auditActor} onValueChange={setAuditActor}>
                    <SelectTrigger id="audit-actor">
                      <SelectValue placeholder="All actors" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">All actors</SelectItem>
                      <SelectItem value="api">API</SelectItem>
                      <SelectItem value="cli">CLI</SelectItem>
                      <SelectItem value="system">System</SelectItem>
                      <SelectItem value="user">User</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="audit-profile-id">Profile ID</Label>
                  <Input
                    id="audit-profile-id"
                    name="audit-profile-id"
                    placeholder="Filter by profile..."
                    value={auditProfileId}
                    onChange={(e) => setAuditProfileId(e.target.value)}
                  />
                </div>
                <div className="flex items-end">
                  <Button onClick={() => refetchAudit()} className="w-full">
                    <Search className="h-4 w-4 mr-2" />
                    Search
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Audit Events</CardTitle>
              <CardDescription>
                {auditData?.total || 0} total events
                {auditData?.has_more && ' (more available)'}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {auditLoading ? (
                <div className="flex items-center justify-center py-8">
                  <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : auditEvents.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <History className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium">No audit events found</h3>
                  <p className="text-muted-foreground">
                    Audit events are recorded when operations are performed
                  </p>
                </div>
              ) : (
                <div className="max-h-[600px] overflow-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-[180px]">Timestamp</TableHead>
                        <TableHead className="w-[150px]">Event Type</TableHead>
                        <TableHead className="w-[100px]">Actor</TableHead>
                        <TableHead className="w-[120px]">Profile</TableHead>
                        <TableHead>Details</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {auditEvents.map((event) => (
                        <TableRow key={event.id}>
                          <TableCell className="font-mono text-xs">
                            {new Date(event.ts * 1000).toLocaleString()}
                          </TableCell>
                          <TableCell>
                            <Badge variant="outline">{event.event_type}</Badge>
                          </TableCell>
                          <TableCell>
                            <Badge variant="secondary">{event.actor}</Badge>
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {event.profile_id ? event.profile_id.slice(0, 8) + '...' : '-'}
                          </TableCell>
                          <TableCell className="max-w-md">
                            <code className="text-xs bg-muted p-1 rounded">
                              {(() => {
                                const details = JSON.stringify(event.details ?? {});
                                return (
                                  <>
                                    {details.slice(0, 100)}
                                    {details.length > 100 && '...'}
                                  </>
                                );
                              })()}
                            </code>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Run Instances Tab */}
        <TabsContent value="runs" className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <Filter className="h-5 w-5" />
                  Filters
                </CardTitle>
                <div className="flex items-center gap-2">
                  <Button variant="outline" size="sm" onClick={clearRunFilters}>
                    Clear
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleCleanupStaleRuns}
                    disabled={cleanupMutation.isPending}
                  >
                    <Trash2 className="h-4 w-4 mr-2" />
                    Cleanup Stale
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => handleExportRuns('csv')}>
                    <Download className="h-4 w-4 mr-2" />
                    CSV
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => handleExportRuns('jsonl')}>
                    <Download className="h-4 w-4 mr-2" />
                    JSONL
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => refetchRuns()}>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Refresh
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-3">
                <div className="grid gap-2">
                  <Label htmlFor="run-status">Status</Label>
                  <Select value={runStatus} onValueChange={setRunStatus}>
                    <SelectTrigger id="run-status">
                      <SelectValue placeholder="All statuses" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">All statuses</SelectItem>
                      <SelectItem value="RUNNING">Running</SelectItem>
                      <SelectItem value="STARTING">Starting</SelectItem>
                      <SelectItem value="STOPPED">Stopped</SelectItem>
                      <SelectItem value="FAILED">Failed</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="run-profile-id">Profile ID</Label>
                  <Input
                    id="run-profile-id"
                    name="run-profile-id"
                    placeholder="Filter by profile..."
                    value={runProfileId}
                    onChange={(e) => setRunProfileId(e.target.value)}
                  />
                </div>
                <div className="flex items-end">
                  <Button onClick={() => refetchRuns()} className="w-full">
                    <Search className="h-4 w-4 mr-2" />
                    Search
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Browser Sessions</CardTitle>
              <CardDescription>
                {runsData?.total || 0} total sessions
                {runsData?.has_more && ' (more available)'}
                <span className="ml-2 text-xs">• Click a row to view browser logs</span>
              </CardDescription>
            </CardHeader>
            <CardContent>
              {runsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : runInstances.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <Activity className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium">No run instances found</h3>
                  <p className="text-muted-foreground">
                    Browser sessions will appear here when profiles are started
                  </p>
                </div>
              ) : (
                <div className="max-h-[600px] overflow-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-[120px]">Run ID</TableHead>
                        <TableHead className="w-[120px]">Profile</TableHead>
                        <TableHead className="w-[80px]">PID</TableHead>
                        <TableHead className="w-[100px]">Status</TableHead>
                        <TableHead className="w-[160px]">Started</TableHead>
                        <TableHead className="w-[100px]">Duration</TableHead>
                        <TableHead>Error</TableHead>
                        <TableHead className="w-[80px]">Logs</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {runInstances.map((instance) => (
                        <TableRow
                          key={instance.id}
                          className="cursor-pointer hover:bg-muted/50"
                          onClick={() => handleSelectRunForBrowserLogs(instance.id)}
                        >
                          <TableCell className="font-mono text-xs">
                            {instance.id.slice(0, 8)}...
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {instance.profile_id ? instance.profile_id.slice(0, 8) + '...' : '-'}
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {instance.pid || '-'}
                          </TableCell>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              {instance.status === 'RUNNING' && (
                                <Play className="h-3 w-3 text-green-500" />
                              )}
                              {instance.status === 'FAILED' && (
                                <AlertCircle className="h-3 w-3 text-destructive" />
                              )}
                              {getStatusBadge(instance.status)}
                            </div>
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {instance.start_ts
                              ? new Date(instance.start_ts * 1000).toLocaleString()
                              : '-'}
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {formatDuration(instance.start_ts, instance.end_ts)}
                          </TableCell>
                          <TableCell className="max-w-md">
                            {instance.error_message ? (
                              <div
                                className="truncate text-xs text-destructive"
                                title={instance.error_message}
                              >
                                {instance.error_message}
                              </div>
                            ) : (
                              '-'
                            )}
                          </TableCell>
                          <TableCell>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleSelectRunForBrowserLogs(instance.id);
                              }}
                            >
                              <Terminal className="h-4 w-4" />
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
        </TabsContent>

        {/* GUI Logs Tab */}
        <TabsContent value="gui" className="space-y-6">
          {/* Summary Cards */}
          {guiLogsSummary && (
            <div className="grid gap-4 md:grid-cols-4">
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium">Total Logs</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{guiLogsSummary.total}</div>
                  <p className="text-xs text-muted-foreground">
                    {guiLogsSummary.recent_hour} in last hour
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <XCircle className="h-4 w-4 text-destructive" />
                    Errors
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-destructive">
                    {guiLogsSummary.by_level?.error || 0}
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-yellow-500" />
                    Warnings
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-yellow-500">
                    {guiLogsSummary.by_level?.warn || 0}
                  </div>
                </CardContent>
              </Card>
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium">By Source</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2 text-xs">
                    {Object.entries(guiLogsSummary.by_source || {}).map(([source, count]) => (
                      <Badge key={source} variant="outline">
                        {source}: {count as number}
                      </Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          )}

          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <Filter className="h-5 w-5" />
                  Filters
                </CardTitle>
                <div className="flex items-center gap-2">
                  <Button variant="outline" size="sm" onClick={clearGUIFilters}>
                    Clear
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleCleanupGUILogs}
                    disabled={cleanupGUILogsMutation.isPending}
                  >
                    <Trash2 className="h-4 w-4 mr-2" />
                    Cleanup Old
                  </Button>
                  <Button
                    variant="destructive"
                    size="sm"
                    onClick={handleClearGUILogs}
                    disabled={clearGUILogsMutation.isPending}
                  >
                    <Trash2 className="h-4 w-4 mr-2" />
                    Clear All
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => { refetchGUILogs(); refetchGUILogsSummary(); }}>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Refresh
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-4">
                <div className="grid gap-2">
                  <Label htmlFor="gui-log-level">Level</Label>
                  <Select value={guiLogLevel} onValueChange={setGuiLogLevel}>
                    <SelectTrigger id="gui-log-level">
                      <SelectValue placeholder="All levels" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">All levels</SelectItem>
                      <SelectItem value="error">Error</SelectItem>
                      <SelectItem value="warn">Warning</SelectItem>
                      <SelectItem value="info">Info</SelectItem>
                      <SelectItem value="debug">Debug</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="gui-log-source">Source</Label>
                  <Select value={guiLogSource} onValueChange={setGuiLogSource}>
                    <SelectTrigger id="gui-log-source">
                      <SelectValue placeholder="All sources" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">All sources</SelectItem>
                      <SelectItem value="console">Console</SelectItem>
                      <SelectItem value="error">JS Error</SelectItem>
                      <SelectItem value="unhandledrejection">Promise Rejection</SelectItem>
                      <SelectItem value="network">Network</SelectItem>
                      <SelectItem value="csp">CSP Violation</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="gui-log-search">Search</Label>
                  <Input
                    id="gui-log-search"
                    name="gui-log-search"
                    placeholder="Search in message..."
                    value={guiLogSearch}
                    onChange={(e) => setGuiLogSearch(e.target.value)}
                  />
                </div>
                <div className="flex items-end">
                  <Button onClick={() => refetchGUILogs()} className="w-full">
                    <Search className="h-4 w-4 mr-2" />
                    Search
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>GUI Log Entries</CardTitle>
              <CardDescription>
                {guiLogsData?.total || 0} total entries
                {guiLogsData?.has_more && ' (more available)'}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {guiLogsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : guiLogs.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <Monitor className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium">No GUI logs found</h3>
                  <p className="text-muted-foreground">
                    GUI logs capture browser console, network, and error events from the frontend
                  </p>
                </div>
              ) : (
                <div className="max-h-[600px] overflow-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-[160px]">Timestamp</TableHead>
                        <TableHead className="w-[80px]">Level</TableHead>
                        <TableHead className="w-[120px]">Source</TableHead>
                        <TableHead>Message</TableHead>
                        <TableHead className="w-[200px]">URL</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {guiLogs.map((log) => (
                        <TableRow key={log.id}>
                          <TableCell className="font-mono text-xs">
                            {new Date(log.ts).toLocaleString()}
                          </TableCell>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              {getLevelIcon(log.level)}
                              {getLevelBadge(log.level)}
                            </div>
                          </TableCell>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              {getGUISourceIcon(log.source)}
                              <Badge variant="outline">{log.source}</Badge>
                            </div>
                          </TableCell>
                          <TableCell className="max-w-md">
                            <div
                              className="truncate text-xs"
                              title={log.message}
                            >
                              {log.message}
                            </div>
                            {log.stack_trace && (
                              <details className="mt-1">
                                <summary className="text-xs text-muted-foreground cursor-pointer">
                                  Stack trace
                                </summary>
                                <pre className="text-xs bg-muted p-2 rounded mt-1 overflow-auto max-h-32">
                                  {log.stack_trace}
                                </pre>
                              </details>
                            )}
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {log.url ? (
                              <div className="truncate" title={log.url}>
                                {log.url.split('/').pop() || log.url}
                                {log.line_number && `:${log.line_number}`}
                                {log.column_number && `:${log.column_number}`}
                              </div>
                            ) : (
                              '-'
                            )}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Browser Logs Tab */}
        <TabsContent value="browser" className="space-y-6">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <Terminal className="h-5 w-5" />
                  Browser DevTools Logs
                </CardTitle>
                <div className="flex items-center gap-2">
                  <Button variant="outline" size="sm" onClick={clearBrowserFilters}>
                    Clear Filters
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleCleanupBrowserLogs}
                    disabled={cleanupBrowserLogsMutation.isPending}
                  >
                    <Trash2 className="h-4 w-4 mr-2" />
                    Cleanup Old
                  </Button>
                  {browserRunId && (
                    <>
                      <Button variant="outline" size="sm" onClick={() => handleExportBrowserLogs('csv')}>
                        <Download className="h-4 w-4 mr-2" />
                        CSV
                      </Button>
                      <Button variant="outline" size="sm" onClick={() => handleExportBrowserLogs('jsonl')}>
                        <Download className="h-4 w-4 mr-2" />
                        JSONL
                      </Button>
                    </>
                  )}
                  <Button variant="outline" size="sm" onClick={() => refetchBrowserLogs()}>
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Refresh
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 md:grid-cols-4">
                <div className="grid gap-2">
                  <Label htmlFor="browser-run-id">Run ID</Label>
                  <Input
                    id="browser-run-id"
                    name="browser-run-id"
                    placeholder="Enter run ID..."
                    value={browserRunId}
                    onChange={(e) => setBrowserRunId(e.target.value)}
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="browser-log-type">Log Type</Label>
                  <Select value={browserLogType} onValueChange={setBrowserLogType}>
                    <SelectTrigger id="browser-log-type">
                      <SelectValue placeholder="All types" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">All types</SelectItem>
                      <SelectItem value="console">Console</SelectItem>
                      <SelectItem value="request">Network Request</SelectItem>
                      <SelectItem value="response">Network Response</SelectItem>
                      <SelectItem value="error">Page Error</SelectItem>
                      <SelectItem value="navigation">Navigation</SelectItem>
                      <SelectItem value="network">Network Failure</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="browser-log-level">Level (Console)</Label>
                  <Select value={browserLogLevel} onValueChange={setBrowserLogLevel}>
                    <SelectTrigger id="browser-log-level">
                      <SelectValue placeholder="All levels" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">All levels</SelectItem>
                      <SelectItem value="error">Error</SelectItem>
                      <SelectItem value="warn">Warning</SelectItem>
                      <SelectItem value="info">Info</SelectItem>
                      <SelectItem value="log">Log</SelectItem>
                      <SelectItem value="debug">Debug</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="flex items-end">
                  <Button onClick={() => refetchBrowserLogs()} className="w-full" disabled={!browserRunId}>
                    <Search className="h-4 w-4 mr-2" />
                    Search
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Summary Cards */}
          {browserLogsSummary && (
            <div className="grid gap-4 md:grid-cols-2">
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <Terminal className="h-4 w-4" />
                    Console Summary
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex gap-4 text-sm">
                    <div className="flex items-center gap-1">
                      <XCircle className="h-3 w-3 text-destructive" />
                      <span>{browserLogsSummary.console.error} errors</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <AlertTriangle className="h-3 w-3 text-yellow-500" />
                      <span>{browserLogsSummary.console.warn} warnings</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <Info className="h-3 w-3 text-blue-500" />
                      <span>{browserLogsSummary.console.info} info</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <FileText className="h-3 w-3" />
                      <span>{browserLogsSummary.console.log} log</span>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <Network className="h-4 w-4" />
                    Network Summary
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex gap-4 text-sm">
                    <div className="flex items-center gap-1">
                      <CheckCircle className="h-3 w-3 text-green-500" />
                      <span>{browserLogsSummary.network.completed} completed</span>
                    </div>
                    <div className="flex items-center gap-1">
                      <XCircle className="h-3 w-3 text-destructive" />
                      <span>{browserLogsSummary.network.failed} failed</span>
                    </div>
                    <div>
                      <span>{formatBytes(browserLogsSummary.network.total_bytes)} transferred</span>
                    </div>
                    <div>
                      <span>~{browserLogsSummary.network.avg_duration_ms.toFixed(0)}ms avg</span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          )}

          {/* Browser Logs Table */}
          <Card>
            <CardHeader>
              <CardTitle>Browser Log Entries</CardTitle>
              <CardDescription>
                {browserRunId ? (
                  <>
                    {browserLogsData?.total || 0} entries for run {browserRunId.slice(0, 8)}...
                    {browserLogsData?.has_more && ' (more available)'}
                  </>
                ) : (
                  'Select a run ID to view browser logs'
                )}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {!browserRunId ? (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <Terminal className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium">No Run Selected</h3>
                  <p className="text-muted-foreground">
                    Enter a run ID above or select a run from the Run Instances tab
                  </p>
                </div>
              ) : browserLogsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : browserLogs.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <Terminal className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium">No browser logs found</h3>
                  <p className="text-muted-foreground">
                    Browser logs are captured when profiles are running
                  </p>
                </div>
              ) : (
                <div className="max-h-[600px] overflow-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-[160px]">Timestamp</TableHead>
                        <TableHead className="w-[100px]">Type</TableHead>
                        <TableHead className="w-[80px]">Level</TableHead>
                        <TableHead className="w-[80px]">Method</TableHead>
                        <TableHead className="w-[80px]">Status</TableHead>
                        <TableHead>URL / Message</TableHead>
                        <TableHead className="w-[80px]">Size</TableHead>
                        <TableHead className="w-[80px]">Time</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {browserLogs.map((log) => (
                        <TableRow key={log.id}>
                          <TableCell className="font-mono text-xs">
                            {new Date(log.ts).toLocaleTimeString()}
                          </TableCell>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              {getLogTypeIcon(log.log_type)}
                              <Badge variant="outline" className="text-xs">
                                {log.log_type}
                              </Badge>
                            </div>
                          </TableCell>
                          <TableCell>
                            {log.level && getLevelBadge(log.level)}
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {log.method || '-'}
                          </TableCell>
                          <TableCell>
                            {getStatusCodeBadge(log.status_code)}
                          </TableCell>
                          <TableCell className="max-w-md">
                            <div
                              className="truncate text-xs"
                              title={log.url || log.message || ''}
                            >
                              {log.message || log.url || '-'}
                            </div>
                            {log.url && log.message && (
                              <div className="text-xs text-muted-foreground truncate" title={log.url}>
                                {log.url}
                              </div>
                            )}
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {formatBytes(log.size_bytes)}
                          </TableCell>
                          <TableCell className="font-mono text-xs">
                            {log.duration_ms ? `${log.duration_ms}ms` : '-'}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
