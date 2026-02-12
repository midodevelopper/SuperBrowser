import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Play,
  Square,
  Copy,
  Trash2,
  MoreHorizontal,
  Plus,
  Search,
  Filter,
  RefreshCw,
} from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import {
  useProfiles,
  useCreateProfile,
  useDeleteProfile,
  useStartProfile,
  useStopProfile,
  useCloneProfile,
  useBulkDeleteProfiles,
  useBulkStartProfiles,
  useBulkStopProfiles,
  useGroups,
  useProfileStatus,
  queryClient,
  type Profile,
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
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
  DialogTrigger,
} from '@/components/ui/dialog';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';

// Component to show real-time profile status
function ProfileStatusBadge({ profileId }: { profileId: string }) {
  const { data: status, isLoading } = useProfileStatus(profileId, {
    enabled: true,
    refetchInterval: 2000, // Poll every 2 seconds for faster updates
  });

  if (isLoading) {
    return <Badge variant="outline">...</Badge>;
  }

  const statusValue = status?.status?.toLowerCase() || 'stopped';
  const isRunning = statusValue === 'running';
  const isStarting = statusValue === 'starting';
  const isFailed = statusValue === 'failed';

  if (isStarting) {
    return (
      <Badge variant="outline" className="bg-yellow-500/10 text-yellow-600 border-yellow-500/30">
        Starting...
      </Badge>
    );
  }

  if (isFailed) {
    return (
      <Badge variant="outline" className="bg-red-500/10 text-red-600 border-red-500/30">
        Failed
      </Badge>
    );
  }

  return (
    <Badge
      variant={isRunning ? 'outline' : 'secondary'}
      className={isRunning ? 'bg-green-500/10 text-green-600 border-green-500/30' : ''}
    >
      {isRunning ? 'Running' : 'Stopped'}
    </Badge>
  );
}

export function ProfilesPage() {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedGroup, setSelectedGroup] = useState<string | null>(null);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [profileToDelete, setProfileToDelete] = useState<string | null>(null);
  const [newProfileName, setNewProfileName] = useState('');
  const [newProfileGroup, setNewProfileGroup] = useState('');
  const [newProfileTags, setNewProfileTags] = useState('');

  // API hooks
  const { data: profilesData, isLoading, refetch } = useProfiles({
    group: selectedGroup || undefined,
    limit: 100,
  });
  const { data: groups } = useGroups();
  const createProfile = useCreateProfile();
  const deleteProfile = useDeleteProfile();
  const startProfile = useStartProfile();
  const stopProfile = useStopProfile();
  const cloneProfile = useCloneProfile();
  const bulkDelete = useBulkDeleteProfiles();
  const bulkStart = useBulkStartProfiles();
  const bulkStop = useBulkStopProfiles();

  // Filter profiles by search query
  const profiles = profilesData?.items.filter((p) =>
    p.name.toLowerCase().includes(searchQuery.toLowerCase())
  ) || [];

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      setSelectedIds(profiles.map((p) => p.id));
    } else {
      setSelectedIds([]);
    }
  };

  const handleSelectProfile = (profileId: string, checked: boolean) => {
    if (checked) {
      setSelectedIds([...selectedIds, profileId]);
    } else {
      setSelectedIds(selectedIds.filter((id) => id !== profileId));
    }
  };

  const handleCreateProfile = async () => {
    try {
      await createProfile.mutateAsync({
        name: newProfileName,
        group_name: newProfileGroup || null,
        tags: newProfileTags ? newProfileTags.split(',').map((t) => t.trim()) : [],
      });
      setCreateDialogOpen(false);
      setNewProfileName('');
      setNewProfileGroup('');
      setNewProfileTags('');
      toast({
        title: 'Profile created',
        description: `${newProfileName} has been created.`,
      });
    } catch (error) {
      toast({
        title: 'Failed to create profile',
        description: 'An error occurred while creating the profile.',
        variant: 'destructive',
      });
      console.error('Failed to create profile:', error);
    }
  };

  const handleDeleteProfile = async () => {
    if (!profileToDelete) return;
    try {
      await deleteProfile.mutateAsync(profileToDelete);
      setDeleteDialogOpen(false);
      setProfileToDelete(null);
      toast({
        title: 'Profile deleted',
        description: 'The profile has been permanently deleted.',
      });
    } catch (error: unknown) {
      const err = error as { response?: { status?: number; data?: { detail?: { code?: string; message?: string } } } };
      if (err?.response?.status === 409) {
        toast({
          title: 'Cannot delete profile',
          description: 'Stop the profile before deleting.',
          variant: 'destructive',
        });
      } else {
        toast({
          title: 'Failed to delete profile',
          description: 'An error occurred while deleting the profile.',
          variant: 'destructive',
        });
      }
      console.error('Failed to delete profile:', error);
    }
  };

  const handleCloneProfile = async (profile: Profile) => {
    try {
      await cloneProfile.mutateAsync({
        profileId: profile.id,
        data: { new_name: `${profile.name} (Copy)` },
      });
      toast({
        title: 'Profile cloned',
        description: `${profile.name} (Copy) has been created.`,
      });
    } catch (error) {
      toast({
        title: 'Failed to clone profile',
        description: 'An error occurred while cloning the profile.',
        variant: 'destructive',
      });
      console.error('Failed to clone profile:', error);
    }
  };

  const handleBulkDelete = async () => {
    const count = selectedIds.length;
    try {
      await bulkDelete.mutateAsync(selectedIds);
      setSelectedIds([]);
      // Refresh all caches
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
      toast({
        title: 'Profiles deleted',
        description: `${count} profile(s) have been deleted.`,
      });
    } catch (error) {
      toast({
        title: 'Failed to delete profiles',
        description: 'Some profiles may not have been deleted. Make sure they are stopped.',
        variant: 'destructive',
      });
      console.error('Failed to bulk delete:', error);
    }
  };

  const handleBulkStart = async () => {
    const count = selectedIds.length;
    try {
      await bulkStart.mutateAsync(selectedIds);
      // Refresh all status caches
      selectedIds.forEach(id => {
        queryClient.invalidateQueries({ queryKey: ['profile-status', id] });
      });
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
      toast({
        title: 'Starting profiles',
        description: `Starting ${count} profile(s)...`,
      });
    } catch (error) {
      toast({
        title: 'Failed to start profiles',
        description: 'Some profiles may not have started. Check if they are locked.',
        variant: 'destructive',
      });
      console.error('Failed to bulk start:', error);
    }
  };

  const handleBulkStop = async () => {
    const count = selectedIds.length;
    try {
      await bulkStop.mutateAsync(selectedIds);
      // Refresh all status caches
      selectedIds.forEach(id => {
        queryClient.invalidateQueries({ queryKey: ['profile-status', id] });
      });
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.invalidateQueries({ queryKey: ['profileStats'] });
      toast({
        title: 'Profiles stopped',
        description: `${count} profile(s) have been stopped.`,
      });
    } catch (error) {
      toast({
        title: 'Failed to stop profiles',
        description: 'Some profiles may not have stopped.',
        variant: 'destructive',
      });
      console.error('Failed to bulk stop:', error);
    }
  };

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-2 flex-1">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search profiles..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-8"
            />
          </div>

          <Select
            value={selectedGroup || ''}
            onValueChange={(value) => setSelectedGroup(value || null)}
          >
            <SelectTrigger className="w-[180px]">
              <Filter className="mr-2 h-4 w-4" />
              <SelectValue placeholder="All Groups" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="">All Groups</SelectItem>
              {(groups as string[] | undefined)?.map((group: string) => (
                <SelectItem key={group} value={group}>
                  {group}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
        </div>

        <div className="flex items-center gap-2">
          {selectedIds.length > 0 && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline">
                  Bulk Actions ({selectedIds.length})
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent>
                <DropdownMenuLabel>Actions</DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={handleBulkStart}>
                  <Play className="mr-2 h-4 w-4" />
                  Start Selected
                </DropdownMenuItem>
                <DropdownMenuItem onClick={handleBulkStop}>
                  <Square className="mr-2 h-4 w-4" />
                  Stop Selected
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={handleBulkDelete}
                  className="text-destructive"
                >
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete Selected
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          )}

          <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
            <DialogTrigger asChild>
              <Button>
                <Plus className="mr-2 h-4 w-4" />
                Create Profile
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Create New Profile</DialogTitle>
                <DialogDescription>
                  Create a new browser profile with isolated data.
                </DialogDescription>
              </DialogHeader>
              <div className="grid gap-4 py-4">
                <div className="grid gap-2">
                  <Label htmlFor="name">Name</Label>
                  <Input
                    id="name"
                    value={newProfileName}
                    onChange={(e) => setNewProfileName(e.target.value)}
                    placeholder="Profile name"
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="group">Group (optional)</Label>
                  <Input
                    id="group"
                    value={newProfileGroup}
                    onChange={(e) => setNewProfileGroup(e.target.value)}
                    placeholder="Group name"
                  />
                </div>
                <div className="grid gap-2">
                  <Label htmlFor="tags">Tags (comma-separated)</Label>
                  <Input
                    id="tags"
                    value={newProfileTags}
                    onChange={(e) => setNewProfileTags(e.target.value)}
                    placeholder="tag1, tag2, tag3"
                  />
                </div>
              </div>
              <DialogFooter>
                <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
                  Cancel
                </Button>
                <Button
                  onClick={handleCreateProfile}
                  disabled={!newProfileName || createProfile.isPending}
                >
                  {createProfile.isPending ? 'Creating...' : 'Create'}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Table */}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-12">
                <Checkbox
                  checked={selectedIds.length === profiles.length && profiles.length > 0}
                  onCheckedChange={handleSelectAll}
                />
              </TableHead>
              <TableHead>Name</TableHead>
              <TableHead>Group</TableHead>
              <TableHead>Tags</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="w-12"></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8">
                  Loading profiles...
                </TableCell>
              </TableRow>
            ) : profiles.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8">
                  No profiles found.{' '}
                  <button
                    className="text-primary hover:underline"
                    onClick={() => setCreateDialogOpen(true)}
                  >
                    Create your first profile
                  </button>
                </TableCell>
              </TableRow>
            ) : (
              profiles.map((profile) => (
                <TableRow key={profile.id}>
                  <TableCell>
                    <Checkbox
                      checked={selectedIds.includes(profile.id)}
                      onCheckedChange={(checked) =>
                        handleSelectProfile(profile.id, checked as boolean)
                      }
                    />
                  </TableCell>
                  <TableCell>
                    <button
                      className="font-medium hover:underline text-left"
                      onClick={() => navigate(`/profiles/${profile.id}`)}
                    >
                      {profile.name}
                    </button>
                  </TableCell>
                  <TableCell>
                    {profile.group_name ? (
                      <Badge variant="outline">{profile.group_name}</Badge>
                    ) : (
                      <span className="text-muted-foreground">-</span>
                    )}
                  </TableCell>
                  <TableCell>
                    <div className="flex gap-1 flex-wrap">
                      {profile.tags?.slice(0, 3).map((tag, tagIdx) => (
                        <Badge key={`${profile.id}-tag-${tagIdx}`} variant="secondary">
                          {tag}
                        </Badge>
                      ))}
                      {profile.tags && profile.tags.length > 3 && (
                        <Badge variant="secondary">+{profile.tags.length - 3}</Badge>
                      )}
                    </div>
                  </TableCell>
                  <TableCell>
                    <ProfileStatusBadge profileId={profile.id} />
                  </TableCell>
                  <TableCell>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon">
                          <MoreHorizontal className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem
                          onClick={async () => {
                            try {
                              await startProfile.mutateAsync({ profileId: profile.id });
                              // Immediately refresh status
                              queryClient.invalidateQueries({ queryKey: ['profile-status', profile.id] });
                              queryClient.invalidateQueries({ queryKey: ['profiles'] });
                              queryClient.invalidateQueries({ queryKey: ['profileStats'] });
                              toast({
                                title: 'Profile starting',
                                description: `${profile.name} is starting...`,
                              });
                            } catch (error: unknown) {
                              const err = error as { response?: { status?: number; data?: { detail?: { code?: string; message?: string } } } };
                              if (err?.response?.status === 409) {
                                const code = err?.response?.data?.detail?.code;
                                if (code === 'PROFILE_LOCKED') {
                                  toast({
                                    title: 'Profile is locked',
                                    description: 'Another session is using this profile. Try again after it\'s released.',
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
                                // Only log unexpected errors
                                console.error('Failed to start profile:', error);
                              }
                            }
                          }}
                        >
                          <Play className="mr-2 h-4 w-4" />
                          Start
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          onClick={async () => {
                            try {
                              await stopProfile.mutateAsync(profile.id);
                              // Immediately refresh status
                              queryClient.invalidateQueries({ queryKey: ['profile-status', profile.id] });
                              queryClient.invalidateQueries({ queryKey: ['profiles'] });
                              queryClient.invalidateQueries({ queryKey: ['profileStats'] });
                              toast({
                                title: 'Profile stopped',
                                description: `${profile.name} has been stopped.`,
                              });
                            } catch (error: unknown) {
                              // PROFILE_NOT_RUNNING is handled by useStopProfile hook (treated as success)
                              // Only show error for unexpected failures
                              const err = error as { code?: string };
                              if (err?.code !== 'PROFILE_NOT_RUNNING') {
                                toast({
                                  title: 'Failed to stop profile',
                                  description: 'An unexpected error occurred.',
                                  variant: 'destructive',
                                });
                                console.error('Failed to stop profile:', error);
                              }
                            }
                          }}
                        >
                          <Square className="mr-2 h-4 w-4" />
                          Stop
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem
                          onClick={() => navigate(`/profiles/${profile.id}`)}
                        >
                          Edit
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          onClick={() => handleCloneProfile(profile)}
                        >
                          <Copy className="mr-2 h-4 w-4" />
                          Clone
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem
                          className="text-destructive"
                          onClick={() => {
                            setProfileToDelete(profile.id);
                            setDeleteDialogOpen(true);
                          }}
                        >
                          <Trash2 className="mr-2 h-4 w-4" />
                          Delete
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination info */}
      {profilesData && (
        <div className="text-sm text-muted-foreground">
          Showing {profiles.length} of {profilesData.total} profiles
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Profile</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this profile? This action cannot be
              undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setDeleteDialogOpen(false);
                setProfileToDelete(null);
              }}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteProfile}
              disabled={deleteProfile.isPending}
            >
              {deleteProfile.isPending ? 'Deleting...' : 'Delete'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
