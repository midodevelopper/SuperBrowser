import { useState } from 'react';
import { Outlet, useLocation, Link } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Toaster } from '@/components/ui/toaster';
import { useProfiles, useProfileStatus, useStopProfile, queryClient } from '@/lib/api';
import { Play, Square, X } from 'lucide-react';
import { Button } from '@/components/ui/button';

const pageTitles: Record<string, string> = {
  '/': 'Dashboard',
  '/profiles': 'Profiles',
  '/proxies': 'Proxies',
  '/cookies': 'Cookies',
  '/tags': 'Tags',
  '/settings': 'Settings',
  '/sync': 'Cloud Sync',
};

// Component to show a single running profile in the bar
function RunningProfileItem({ profileId, profileName }: { profileId: string; profileName: string }) {
  const { data: status } = useProfileStatus(profileId, { refetchInterval: 3000 });
  const stopProfile = useStopProfile();

  const isRunning = status?.status === 'running';
  const isStarting = status?.status === 'starting';

  if (!isRunning && !isStarting) {
    return null;
  }

  const handleStop = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    try {
      await stopProfile.mutateAsync(profileId);
      // Invalidate status cache
      queryClient.invalidateQueries({ queryKey: ['profile-status', profileId] });
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
    } catch (error: unknown) {
      // PROFILE_NOT_RUNNING is handled by useStopProfile hook (treated as success)
      // Only log unexpected errors
      const err = error as { code?: string };
      if (err?.code !== 'PROFILE_NOT_RUNNING') {
        console.error('Failed to stop profile:', error);
      }
    }
  };

  return (
    <Link
      to={`/profiles/${profileId}`}
      className="flex items-center gap-2 px-3 py-1.5 bg-green-500/10 border border-green-500/30 rounded-full hover:bg-green-500/20 transition-colors"
    >
      {isStarting ? (
        <div className="h-2 w-2 rounded-full bg-yellow-500 animate-pulse" />
      ) : (
        <Play className="h-3 w-3 text-green-500 fill-green-500" />
      )}
      <span className="text-sm font-medium text-green-700 dark:text-green-400 max-w-[120px] truncate">
        {profileName}
      </span>
      <Button
        variant="ghost"
        size="icon"
        className="h-5 w-5 hover:bg-red-500/20 rounded-full"
        onClick={handleStop}
        disabled={stopProfile.isPending}
      >
        {stopProfile.isPending ? (
          <Square className="h-3 w-3 animate-pulse" />
        ) : (
          <X className="h-3 w-3 text-muted-foreground hover:text-red-500" />
        )}
      </Button>
    </Link>
  );
}

// Running profiles bar component
function RunningProfilesBar() {
  const { data: profilesData } = useProfiles({ limit: 100, status: 'running' });

  if (!profilesData || profilesData.items.length === 0) {
    return null;
  }

  return (
    <div className="flex items-center gap-2 ml-6 pl-6 border-l">
      <span className="text-xs text-muted-foreground">Running:</span>
      <div className="flex items-center gap-2 flex-wrap">
        {profilesData.items.map((profile) => (
          <RunningProfileItem
            key={profile.id}
            profileId={profile.id}
            profileName={profile.name}
          />
        ))}
      </div>
    </div>
  );
}

export function MainLayout() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const location = useLocation();

  // Get page title from path, handling dynamic routes
  const getPageTitle = () => {
    const path = location.pathname;
    if (pageTitles[path]) return pageTitles[path];
    if (path.startsWith('/profiles/')) return 'Profile Details';
    return 'Super Browser';
  };

  return (
    <div className="flex h-screen bg-background">
      <Sidebar collapsed={sidebarCollapsed} onCollapsedChange={setSidebarCollapsed} />
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Header */}
        <header className="flex h-14 items-center border-b px-6">
          <h1 className="text-xl font-semibold">{getPageTitle()}</h1>
          <RunningProfilesBar />
        </header>

        {/* Main Content */}
        <ScrollArea className="flex-1">
          <main className="p-6">
            <Outlet />
          </main>
        </ScrollArea>
      </div>
      <Toaster />
    </div>
  );
}
