import { useState } from 'react';
import {
  Users,
  Search,
  Plus,
  Trash2,
  Edit,
  RefreshCw,
  MoreHorizontal,
  Play,
  Square,
  Pause,
  Link2,
  Mouse,
  Keyboard,
  ArrowDown,
  Navigation,
  Settings,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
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
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Checkbox } from '@/components/ui/checkbox';

// Types
interface SyncSession {
  id: string;
  name: string;
  master_profile_id: string;
  follower_profile_ids: string[];
  mirror_mouse: boolean;
  mirror_keyboard: boolean;
  mirror_scroll: boolean;
  mirror_navigation: boolean;
  delay_variance_ms: number;
  status: 'inactive' | 'active' | 'paused';
  last_active_at: number | null;
  created_at: number;
}

interface SessionFormData {
  name: string;
  master_profile_id: string;
  follower_profile_ids: string;
  mirror_mouse: boolean;
  mirror_keyboard: boolean;
  mirror_scroll: boolean;
  mirror_navigation: boolean;
  delay_variance_ms: number;
}

const defaultFormData: SessionFormData = {
  name: '',
  master_profile_id: '',
  follower_profile_ids: '',
  mirror_mouse: true,
  mirror_keyboard: true,
  mirror_scroll: true,
  mirror_navigation: true,
  delay_variance_ms: 100,
};

// Mock data
const useMockData = () => {
  const [sessions] = useState<SyncSession[]>([
    {
      id: '1',
      name: 'Test Sync Session',
      master_profile_id: 'abc123',
      follower_profile_ids: ['def456', 'ghi789'],
      mirror_mouse: true,
      mirror_keyboard: true,
      mirror_scroll: true,
      mirror_navigation: true,
      delay_variance_ms: 100,
      status: 'inactive',
      last_active_at: null,
      created_at: Date.now(),
    },
  ]);
  return { sessions, isLoading: false, refetch: () => {} };
};

export function SynchronizerPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(null);
  const [formData, setFormData] = useState<SessionFormData>(defaultFormData);

  const { sessions, isLoading, refetch } = useMockData();

  const filteredSessions = sessions.filter((session) => {
    const matchesSearch = !searchQuery ||
      session.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      session.master_profile_id.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesSearch;
  });

  const activeSessions = sessions.filter((s) => s.status === 'active').length;
  const totalFollowers = sessions.reduce((sum, s) => sum + s.follower_profile_ids.length, 0);

  const handleCreate = async () => {
    console.log('Creating session:', formData);
    setCreateDialogOpen(false);
    setFormData(defaultFormData);
  };

  const handleEditSession = (sessionId: string) => {
    const session = sessions.find((s) => s.id === sessionId);
    if (session) {
      setSelectedSessionId(sessionId);
      setFormData({
        name: session.name,
        master_profile_id: session.master_profile_id,
        follower_profile_ids: session.follower_profile_ids.join(', '),
        mirror_mouse: session.mirror_mouse,
        mirror_keyboard: session.mirror_keyboard,
        mirror_scroll: session.mirror_scroll,
        mirror_navigation: session.mirror_navigation,
        delay_variance_ms: session.delay_variance_ms,
      });
      setEditDialogOpen(true);
    }
  };

  const handleUpdate = async () => {
    console.log('Updating session:', selectedSessionId, formData);
    setEditDialogOpen(false);
    setSelectedSessionId(null);
    setFormData(defaultFormData);
  };

  const handleDelete = async () => {
    console.log('Deleting session:', selectedSessionId);
    setDeleteDialogOpen(false);
    setSelectedSessionId(null);
  };

  const handleStart = async (sessionId: string) => {
    console.log('Starting session:', sessionId);
  };

  const handleStop = async (sessionId: string) => {
    console.log('Stopping session:', sessionId);
  };

  const handlePause = async (sessionId: string) => {
    console.log('Pausing session:', sessionId);
  };

  const getStatusBadge = (status: SyncSession['status']) => {
    switch (status) {
      case 'active':
        return (
          <Badge variant="default" className="bg-green-500">
            <Play className="mr-1 h-3 w-3" />
            Active
          </Badge>
        );
      case 'paused':
        return (
          <Badge variant="secondary">
            <Pause className="mr-1 h-3 w-3" />
            Paused
          </Badge>
        );
      default:
        return (
          <Badge variant="outline">
            <Square className="mr-1 h-3 w-3" />
            Inactive
          </Badge>
        );
    }
  };

  const getMirrorBadges = (session: SyncSession) => {
    const badges = [];
    if (session.mirror_mouse) badges.push(<Mouse key="mouse" className="h-4 w-4" />);
    if (session.mirror_keyboard) badges.push(<Keyboard key="keyboard" className="h-4 w-4" />);
    if (session.mirror_scroll) badges.push(<ArrowDown key="scroll" className="h-4 w-4" />);
    if (session.mirror_navigation) badges.push(<Navigation key="nav" className="h-4 w-4" />);
    return (
      <div className="flex items-center gap-1 text-muted-foreground">
        {badges}
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Profile Synchronizer</h1>
          <p className="text-muted-foreground">
            Mirror input events across multiple browser profiles
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button onClick={() => setCreateDialogOpen(true)}>
            <Plus className="mr-2 h-4 w-4" />
            Create Session
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Sessions</CardTitle>
            <Link2 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{sessions.length}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Sessions</CardTitle>
            <Play className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{activeSessions}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Follower Profiles</CardTitle>
            <Users className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{totalFollowers}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Events Mirrored</CardTitle>
            <Mouse className="h-4 w-4 text-purple-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">-</div>
            <p className="text-xs text-muted-foreground">This session</p>
          </CardContent>
        </Card>
      </div>

      {/* Search */}
      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search sessions..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="pl-8"
        />
      </div>

      {/* Sessions Table */}
      <Card>
        <CardHeader>
          <CardTitle>Sync Sessions</CardTitle>
          <CardDescription>
            Manage input synchronization sessions
          </CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : filteredSessions.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Users className="h-12 w-12 text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium">No sync sessions</h3>
              <p className="text-muted-foreground">
                Create a session to synchronize input across profiles.
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Master</TableHead>
                  <TableHead>Followers</TableHead>
                  <TableHead>Mirroring</TableHead>
                  <TableHead>Delay</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="w-[150px]">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredSessions.map((session) => (
                  <TableRow key={session.id}>
                    <TableCell>
                      <div className="font-medium">{session.name}</div>
                    </TableCell>
                    <TableCell>
                      <code className="text-xs bg-muted px-1 py-0.5 rounded">
                        {session.master_profile_id.slice(0, 8)}...
                      </code>
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">
                        {session.follower_profile_ids.length} profiles
                      </Badge>
                    </TableCell>
                    <TableCell>{getMirrorBadges(session)}</TableCell>
                    <TableCell>
                      <span className="text-sm text-muted-foreground">
                        {session.delay_variance_ms}ms
                      </span>
                    </TableCell>
                    <TableCell>{getStatusBadge(session.status)}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        {session.status === 'active' ? (
                          <>
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handlePause(session.id)}
                              title="Pause"
                            >
                              <Pause className="h-4 w-4" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleStop(session.id)}
                              title="Stop"
                            >
                              <Square className="h-4 w-4" />
                            </Button>
                          </>
                        ) : (
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleStart(session.id)}
                            title="Start"
                          >
                            <Play className="h-4 w-4" />
                          </Button>
                        )}
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onClick={() => handleEditSession(session.id)}>
                              <Edit className="mr-2 h-4 w-4" />
                              Edit
                            </DropdownMenuItem>
                            <DropdownMenuItem>
                              <Settings className="mr-2 h-4 w-4" />
                              Configure
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              className="text-destructive"
                              onClick={() => {
                                setSelectedSessionId(session.id);
                                setDeleteDialogOpen(true);
                              }}
                            >
                              <Trash2 className="mr-2 h-4 w-4" />
                              Delete
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Create Session Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Create Sync Session</DialogTitle>
            <DialogDescription>
              Set up a new session to mirror input across profiles
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Session Name</Label>
              <Input
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="My Sync Session"
              />
            </div>
            <div className="space-y-2">
              <Label>Master Profile ID</Label>
              <Input
                value={formData.master_profile_id}
                onChange={(e) => setFormData({ ...formData, master_profile_id: e.target.value })}
                placeholder="Profile ID that drives input"
              />
            </div>
            <div className="space-y-2">
              <Label>Follower Profile IDs (comma-separated)</Label>
              <Input
                value={formData.follower_profile_ids}
                onChange={(e) => setFormData({ ...formData, follower_profile_ids: e.target.value })}
                placeholder="id1, id2, id3"
              />
            </div>

            <div className="space-y-3">
              <Label>Mirror Events</Label>
              <div className="grid grid-cols-2 gap-3">
                <div className="flex items-center space-x-2">
                  <Checkbox
                    id="mirror-mouse"
                    checked={formData.mirror_mouse}
                    onCheckedChange={(checked) => setFormData({ ...formData, mirror_mouse: !!checked })}
                  />
                  <Label htmlFor="mirror-mouse" className="flex items-center gap-2">
                    <Mouse className="h-4 w-4" /> Mouse
                  </Label>
                </div>
                <div className="flex items-center space-x-2">
                  <Checkbox
                    id="mirror-keyboard"
                    checked={formData.mirror_keyboard}
                    onCheckedChange={(checked) => setFormData({ ...formData, mirror_keyboard: !!checked })}
                  />
                  <Label htmlFor="mirror-keyboard" className="flex items-center gap-2">
                    <Keyboard className="h-4 w-4" /> Keyboard
                  </Label>
                </div>
                <div className="flex items-center space-x-2">
                  <Checkbox
                    id="mirror-scroll"
                    checked={formData.mirror_scroll}
                    onCheckedChange={(checked) => setFormData({ ...formData, mirror_scroll: !!checked })}
                  />
                  <Label htmlFor="mirror-scroll" className="flex items-center gap-2">
                    <ArrowDown className="h-4 w-4" /> Scroll
                  </Label>
                </div>
                <div className="flex items-center space-x-2">
                  <Checkbox
                    id="mirror-navigation"
                    checked={formData.mirror_navigation}
                    onCheckedChange={(checked) => setFormData({ ...formData, mirror_navigation: !!checked })}
                  />
                  <Label htmlFor="mirror-navigation" className="flex items-center gap-2">
                    <Navigation className="h-4 w-4" /> Navigation
                  </Label>
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <Label>Delay Variance: {formData.delay_variance_ms}ms</Label>
              <Slider
                value={[formData.delay_variance_ms]}
                onValueChange={([value]) => setFormData({ ...formData, delay_variance_ms: value })}
                min={0}
                max={500}
                step={10}
              />
              <p className="text-xs text-muted-foreground">
                Random delay added to events for more natural behavior
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleCreate}
              disabled={!formData.name || !formData.master_profile_id || !formData.follower_profile_ids}
            >
              Create Session
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Session Dialog */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Edit Sync Session</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Session Name</Label>
              <Input
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              />
            </div>
            <div className="space-y-2">
              <Label>Master Profile ID</Label>
              <Input
                value={formData.master_profile_id}
                onChange={(e) => setFormData({ ...formData, master_profile_id: e.target.value })}
              />
            </div>
            <div className="space-y-2">
              <Label>Follower Profile IDs</Label>
              <Input
                value={formData.follower_profile_ids}
                onChange={(e) => setFormData({ ...formData, follower_profile_ids: e.target.value })}
              />
            </div>

            <div className="space-y-3">
              <Label>Mirror Events</Label>
              <div className="grid grid-cols-2 gap-3">
                <div className="flex items-center space-x-2">
                  <Checkbox
                    checked={formData.mirror_mouse}
                    onCheckedChange={(checked) => setFormData({ ...formData, mirror_mouse: !!checked })}
                  />
                  <Label className="flex items-center gap-2">
                    <Mouse className="h-4 w-4" /> Mouse
                  </Label>
                </div>
                <div className="flex items-center space-x-2">
                  <Checkbox
                    checked={formData.mirror_keyboard}
                    onCheckedChange={(checked) => setFormData({ ...formData, mirror_keyboard: !!checked })}
                  />
                  <Label className="flex items-center gap-2">
                    <Keyboard className="h-4 w-4" /> Keyboard
                  </Label>
                </div>
                <div className="flex items-center space-x-2">
                  <Checkbox
                    checked={formData.mirror_scroll}
                    onCheckedChange={(checked) => setFormData({ ...formData, mirror_scroll: !!checked })}
                  />
                  <Label className="flex items-center gap-2">
                    <ArrowDown className="h-4 w-4" /> Scroll
                  </Label>
                </div>
                <div className="flex items-center space-x-2">
                  <Checkbox
                    checked={formData.mirror_navigation}
                    onCheckedChange={(checked) => setFormData({ ...formData, mirror_navigation: !!checked })}
                  />
                  <Label className="flex items-center gap-2">
                    <Navigation className="h-4 w-4" /> Navigation
                  </Label>
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <Label>Delay Variance: {formData.delay_variance_ms}ms</Label>
              <Slider
                value={[formData.delay_variance_ms]}
                onValueChange={([value]) => setFormData({ ...formData, delay_variance_ms: value })}
                min={0}
                max={500}
                step={10}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleUpdate}>Save Changes</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Session Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Sync Session</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this session? Active synchronization will be stopped.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDelete}>
              Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
