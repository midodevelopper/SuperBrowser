import { useHealth, useProfileStats } from '@/lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Monitor, Play, Square, FolderOpen, Activity, Server } from 'lucide-react';

interface StatCardProps {
  title: string;
  value: number | string;
  description?: string;
  icon: React.ReactNode;
  className?: string;
}

function StatCard({ title, value, description, icon, className }: StatCardProps) {
  return (
    <Card className={className}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        {icon}
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        {description && (
          <p className="text-xs text-muted-foreground">{description}</p>
        )}
      </CardContent>
    </Card>
  );
}

function Dashboard() {
  const { data: health, isLoading: healthLoading, error: healthError } = useHealth();
  const { data: stats, isLoading: statsLoading } = useProfileStats();

  const isLoading = healthLoading || statsLoading;

  return (
    <div className="space-y-6">
      {/* Connection Status */}
      <div className="mb-6">
        <div className="flex items-center gap-2">
          <div
            className={`h-2 w-2 rounded-full ${
              healthError
                ? 'bg-red-500'
                : health
                ? 'bg-green-500'
                : 'bg-yellow-500 animate-pulse'
            }`}
          />
          <span className="text-sm text-muted-foreground">
            {healthError
              ? 'Backend disconnected'
              : health
              ? `Connected to engine v${health.version}`
              : 'Connecting...'}
          </span>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Profiles"
          value={isLoading ? '...' : stats?.total ?? 0}
          description="Browser profiles created"
          icon={<Monitor className="h-4 w-4 text-muted-foreground" />}
        />
        <StatCard
          title="Running"
          value={isLoading ? '...' : stats?.running ?? 0}
          description="Active browser sessions"
          icon={<Play className="h-4 w-4 text-green-500" />}
          className={stats?.running && stats.running > 0 ? 'border-green-500/50' : ''}
        />
        <StatCard
          title="Stopped"
          value={isLoading ? '...' : stats?.stopped ?? 0}
          description="Idle profiles"
          icon={<Square className="h-4 w-4 text-muted-foreground" />}
        />
        <StatCard
          title="Groups"
          value={isLoading ? '...' : stats?.groups ?? 0}
          description="Profile groups"
          icon={<FolderOpen className="h-4 w-4 text-muted-foreground" />}
        />
      </div>

      {/* System Info */}
      <div className="mt-8">
        <h2 className="text-xl font-semibold mb-4">System Status</h2>
        <div className="grid gap-4 md:grid-cols-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Engine Status</CardTitle>
              <Server className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Status</span>
                  <span className="text-sm font-medium">
                    {healthError ? 'Offline' : health?.status ?? 'Unknown'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Version</span>
                  <span className="text-sm font-medium">{health?.version ?? '-'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Uptime</span>
                  <span className="text-sm font-medium">
                    {health?.uptime_seconds
                      ? formatUptime(health.uptime_seconds)
                      : '-'}
                  </span>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Activity</CardTitle>
              <Activity className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-sm text-muted-foreground">
                {stats?.running && stats.running > 0 ? (
                  <p>
                    {stats.running} profile{stats.running > 1 ? 's' : ''} currently running
                  </p>
                ) : (
                  <p>No active browser sessions</p>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

function formatUptime(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m`;
  return `${Math.floor(seconds / 86400)}d ${Math.floor((seconds % 86400) / 3600)}h`;
}

export default Dashboard;
