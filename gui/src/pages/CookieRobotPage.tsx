import { useState } from 'react';
import {
  Cookie,
  Search,
  Plus,
  Trash2,
  Edit,
  RefreshCw,
  MoreHorizontal,
  Play,
  Square,
  Globe,
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Progress } from '@/components/ui/progress';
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Switch } from '@/components/ui/switch';

// Types
interface WarmingSite {
  id: string;
  url: string;
  name: string;
  category: string | null;
  warm_duration_seconds: number;
  scroll_behavior: string;
  enabled: boolean;
  is_default: boolean;
  created_at: number;
}

interface WarmingRun {
  id: string;
  profile_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  sites_total: number;
  sites_visited: number;
  sites_failed: number;
  cookies_collected: number;
  localstorage_items: number;
  started_at: number | null;
  completed_at: number | null;
  duration_seconds: number | null;
  error_message: string | null;
  created_at: number;
}

interface SiteFormData {
  url: string;
  name: string;
  category: string;
  warm_duration_seconds: number;
  scroll_behavior: string;
  enabled: boolean;
}

const defaultSiteFormData: SiteFormData = {
  url: '',
  name: '',
  category: '',
  warm_duration_seconds: 30,
  scroll_behavior: 'medium',
  enabled: true,
};

// Mock data
const useMockData = () => {
  const [sites] = useState<WarmingSite[]>([
    { id: '1', url: 'https://www.google.com', name: 'Google', category: 'search', warm_duration_seconds: 30, scroll_behavior: 'medium', enabled: true, is_default: true, created_at: Date.now() },
    { id: '2', url: 'https://www.youtube.com', name: 'YouTube', category: 'video', warm_duration_seconds: 45, scroll_behavior: 'heavy', enabled: true, is_default: true, created_at: Date.now() },
    { id: '3', url: 'https://www.facebook.com', name: 'Facebook', category: 'social', warm_duration_seconds: 30, scroll_behavior: 'medium', enabled: true, is_default: true, created_at: Date.now() },
  ]);
  const [runs] = useState<WarmingRun[]>([]);
  return { sites, runs, isLoading: false, refetch: () => {} };
};

export function CookieRobotPage() {
  const [activeTab, setActiveTab] = useState('sites');
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string | null>(null);
  const [createSiteDialogOpen, setCreateSiteDialogOpen] = useState(false);
  const [editSiteDialogOpen, setEditSiteDialogOpen] = useState(false);
  const [deleteSiteDialogOpen, setDeleteSiteDialogOpen] = useState(false);
  const [warmDialogOpen, setWarmDialogOpen] = useState(false);
  const [selectedSiteId, setSelectedSiteId] = useState<string | null>(null);
  const [siteFormData, setSiteFormData] = useState<SiteFormData>(defaultSiteFormData);
  const [warmProfileId, setWarmProfileId] = useState('');
  const [warmMaxSites, setWarmMaxSites] = useState(10);
  const [warmHeadless, setWarmHeadless] = useState(true);

  const { sites, runs, refetch } = useMockData();

  const filteredSites = sites.filter((site) => {
    const matchesSearch = !searchQuery ||
      site.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      site.url.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesCategory = !categoryFilter || site.category === categoryFilter;
    return matchesSearch && matchesCategory;
  });

  const categories = [...new Set(sites.map((s) => s.category).filter(Boolean))];

  const handleCreateSite = async () => {
    console.log('Creating site:', siteFormData);
    setCreateSiteDialogOpen(false);
    setSiteFormData(defaultSiteFormData);
  };

  const handleEditSite = (siteId: string) => {
    const site = sites.find((s) => s.id === siteId);
    if (site) {
      setSelectedSiteId(siteId);
      setSiteFormData({
        url: site.url,
        name: site.name,
        category: site.category || '',
        warm_duration_seconds: site.warm_duration_seconds,
        scroll_behavior: site.scroll_behavior,
        enabled: site.enabled,
      });
      setEditSiteDialogOpen(true);
    }
  };

  const handleUpdateSite = async () => {
    console.log('Updating site:', selectedSiteId, siteFormData);
    setEditSiteDialogOpen(false);
    setSelectedSiteId(null);
    setSiteFormData(defaultSiteFormData);
  };

  const handleDeleteSite = async () => {
    console.log('Deleting site:', selectedSiteId);
    setDeleteSiteDialogOpen(false);
    setSelectedSiteId(null);
  };

  const handleStartWarming = async () => {
    console.log('Starting warming for profile:', warmProfileId);
    setWarmDialogOpen(false);
    setWarmProfileId('');
  };

  const handleCancelRun = async (runId: string) => {
    console.log('Cancelling run:', runId);
  };

  const getStatusBadge = (status: WarmingRun['status']) => {
    switch (status) {
      case 'pending':
        return <Badge variant="outline"><Clock className="mr-1 h-3 w-3" />Pending</Badge>;
      case 'running':
        return <Badge variant="default" className="bg-blue-500"><RefreshCw className="mr-1 h-3 w-3 animate-spin" />Running</Badge>;
      case 'completed':
        return <Badge variant="default" className="bg-green-500"><CheckCircle className="mr-1 h-3 w-3" />Completed</Badge>;
      case 'failed':
        return <Badge variant="destructive"><XCircle className="mr-1 h-3 w-3" />Failed</Badge>;
      case 'cancelled':
        return <Badge variant="secondary"><AlertCircle className="mr-1 h-3 w-3" />Cancelled</Badge>;
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  const getScrollBadge = (behavior: string) => {
    const colors: Record<string, string> = {
      none: 'bg-gray-100 text-gray-600',
      light: 'bg-green-100 text-green-700',
      medium: 'bg-blue-100 text-blue-700',
      heavy: 'bg-purple-100 text-purple-700',
    };
    return <Badge variant="outline" className={colors[behavior] || ''}>{behavior}</Badge>;
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Cookie Robot</h1>
          <p className="text-muted-foreground">
            Automate profile warming to build realistic browsing history
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button onClick={() => setWarmDialogOpen(true)}>
            <Play className="mr-2 h-4 w-4" />
            Warm Profile
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Sites</CardTitle>
            <Globe className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{sites.length}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Runs</CardTitle>
            <RefreshCw className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {runs.filter((r) => r.status === 'running').length}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Completed Today</CardTitle>
            <CheckCircle className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {runs.filter((r) => r.status === 'completed').length}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Cookies Collected</CardTitle>
            <Cookie className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {runs.reduce((sum, r) => sum + r.cookies_collected, 0)}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="sites">
            <Globe className="mr-2 h-4 w-4" />
            Warming Sites
          </TabsTrigger>
          <TabsTrigger value="runs">
            <Clock className="mr-2 h-4 w-4" />
            Run History
          </TabsTrigger>
        </TabsList>

        <TabsContent value="sites" className="space-y-4">
          {/* Sites Filters */}
          <div className="flex gap-4">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search sites..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-8"
              />
            </div>
            <Select
              value={categoryFilter || 'all'}
              onValueChange={(v) => setCategoryFilter(v === 'all' ? null : v)}
            >
              <SelectTrigger className="w-[150px]">
                <SelectValue placeholder="Category" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Categories</SelectItem>
                {categories.map((cat) => (
                  <SelectItem key={cat} value={cat || ''}>{cat}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button onClick={() => setCreateSiteDialogOpen(true)}>
              <Plus className="mr-2 h-4 w-4" />
              Add Site
            </Button>
          </div>

          {/* Sites Table */}
          <Card>
            <CardContent className="pt-6">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Site</TableHead>
                    <TableHead>Category</TableHead>
                    <TableHead>Duration</TableHead>
                    <TableHead>Scroll</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="w-[100px]">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredSites.map((site) => (
                    <TableRow key={site.id}>
                      <TableCell>
                        <div>
                          <div className="font-medium">{site.name}</div>
                          <div className="text-xs text-muted-foreground truncate max-w-[200px]">
                            {site.url}
                          </div>
                        </div>
                      </TableCell>
                      <TableCell>
                        {site.category ? (
                          <Badge variant="outline">{site.category}</Badge>
                        ) : (
                          <span className="text-muted-foreground">-</span>
                        )}
                      </TableCell>
                      <TableCell>{site.warm_duration_seconds}s</TableCell>
                      <TableCell>{getScrollBadge(site.scroll_behavior)}</TableCell>
                      <TableCell>
                        {site.enabled ? (
                          <Badge variant="outline" className="text-green-600">Active</Badge>
                        ) : (
                          <Badge variant="outline" className="text-gray-400">Disabled</Badge>
                        )}
                      </TableCell>
                      <TableCell>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onClick={() => handleEditSite(site.id)}>
                              <Edit className="mr-2 h-4 w-4" />
                              Edit
                            </DropdownMenuItem>
                            {!site.is_default && (
                              <DropdownMenuItem
                                className="text-destructive"
                                onClick={() => {
                                  setSelectedSiteId(site.id);
                                  setDeleteSiteDialogOpen(true);
                                }}
                              >
                                <Trash2 className="mr-2 h-4 w-4" />
                                Delete
                              </DropdownMenuItem>
                            )}
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="runs" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Recent Warming Runs</CardTitle>
              <CardDescription>Track profile warming progress and history</CardDescription>
            </CardHeader>
            <CardContent>
              {runs.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <Cookie className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium">No warming runs yet</h3>
                  <p className="text-muted-foreground">
                    Start a warming run to build browsing history for your profiles.
                  </p>
                </div>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Profile</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Progress</TableHead>
                      <TableHead>Cookies</TableHead>
                      <TableHead>Duration</TableHead>
                      <TableHead className="w-[100px]">Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {runs.map((run) => (
                      <TableRow key={run.id}>
                        <TableCell className="font-mono text-sm">{run.profile_id.slice(0, 8)}...</TableCell>
                        <TableCell>{getStatusBadge(run.status)}</TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            <Progress
                              value={(run.sites_visited / run.sites_total) * 100}
                              className="w-[100px]"
                            />
                            <span className="text-sm text-muted-foreground">
                              {run.sites_visited}/{run.sites_total}
                            </span>
                          </div>
                        </TableCell>
                        <TableCell>{run.cookies_collected}</TableCell>
                        <TableCell>
                          {run.duration_seconds ? `${run.duration_seconds}s` : '-'}
                        </TableCell>
                        <TableCell>
                          {run.status === 'running' && (
                            <Button
                              variant="ghost"
                              size="icon"
                              onClick={() => handleCancelRun(run.id)}
                            >
                              <Square className="h-4 w-4" />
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

      {/* Create Site Dialog */}
      <Dialog open={createSiteDialogOpen} onOpenChange={setCreateSiteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Warming Site</DialogTitle>
            <DialogDescription>
              Add a new site to the warming rotation
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>URL</Label>
              <Input
                value={siteFormData.url}
                onChange={(e) => setSiteFormData({ ...siteFormData, url: e.target.value })}
                placeholder="https://www.example.com"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Name</Label>
                <Input
                  value={siteFormData.name}
                  onChange={(e) => setSiteFormData({ ...siteFormData, name: e.target.value })}
                  placeholder="Example Site"
                />
              </div>
              <div className="space-y-2">
                <Label>Category</Label>
                <Input
                  value={siteFormData.category}
                  onChange={(e) => setSiteFormData({ ...siteFormData, category: e.target.value })}
                  placeholder="search, social, etc."
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Duration (seconds)</Label>
                <Input
                  type="number"
                  min={5}
                  max={300}
                  value={siteFormData.warm_duration_seconds}
                  onChange={(e) => setSiteFormData({ ...siteFormData, warm_duration_seconds: parseInt(e.target.value) || 30 })}
                />
              </div>
              <div className="space-y-2">
                <Label>Scroll Behavior</Label>
                <Select
                  value={siteFormData.scroll_behavior}
                  onValueChange={(v) => setSiteFormData({ ...siteFormData, scroll_behavior: v })}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">None</SelectItem>
                    <SelectItem value="light">Light</SelectItem>
                    <SelectItem value="medium">Medium</SelectItem>
                    <SelectItem value="heavy">Heavy</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Switch
                id="site-enabled"
                checked={siteFormData.enabled}
                onCheckedChange={(checked) => setSiteFormData({ ...siteFormData, enabled: checked })}
              />
              <Label htmlFor="site-enabled">Enabled</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateSiteDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreateSite} disabled={!siteFormData.url || !siteFormData.name}>
              Add Site
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Site Dialog */}
      <Dialog open={editSiteDialogOpen} onOpenChange={setEditSiteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Warming Site</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>URL</Label>
              <Input
                value={siteFormData.url}
                onChange={(e) => setSiteFormData({ ...siteFormData, url: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Name</Label>
                <Input
                  value={siteFormData.name}
                  onChange={(e) => setSiteFormData({ ...siteFormData, name: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label>Category</Label>
                <Input
                  value={siteFormData.category}
                  onChange={(e) => setSiteFormData({ ...siteFormData, category: e.target.value })}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Duration (seconds)</Label>
                <Input
                  type="number"
                  value={siteFormData.warm_duration_seconds}
                  onChange={(e) => setSiteFormData({ ...siteFormData, warm_duration_seconds: parseInt(e.target.value) || 30 })}
                />
              </div>
              <div className="space-y-2">
                <Label>Scroll Behavior</Label>
                <Select
                  value={siteFormData.scroll_behavior}
                  onValueChange={(v) => setSiteFormData({ ...siteFormData, scroll_behavior: v })}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">None</SelectItem>
                    <SelectItem value="light">Light</SelectItem>
                    <SelectItem value="medium">Medium</SelectItem>
                    <SelectItem value="heavy">Heavy</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Switch
                checked={siteFormData.enabled}
                onCheckedChange={(checked) => setSiteFormData({ ...siteFormData, enabled: checked })}
              />
              <Label>Enabled</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditSiteDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleUpdateSite}>Save Changes</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Warm Profile Dialog */}
      <Dialog open={warmDialogOpen} onOpenChange={setWarmDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Start Profile Warming</DialogTitle>
            <DialogDescription>
              Start a warming run to build realistic browsing history
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Profile ID</Label>
              <Input
                value={warmProfileId}
                onChange={(e) => setWarmProfileId(e.target.value)}
                placeholder="Enter profile ID"
              />
            </div>
            <div className="space-y-2">
              <Label>Max Sites</Label>
              <Input
                type="number"
                min={1}
                max={50}
                value={warmMaxSites}
                onChange={(e) => setWarmMaxSites(parseInt(e.target.value) || 10)}
              />
            </div>
            <div className="flex items-center space-x-2">
              <Switch
                id="headless"
                checked={warmHeadless}
                onCheckedChange={setWarmHeadless}
              />
              <Label htmlFor="headless">Headless Mode</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setWarmDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleStartWarming} disabled={!warmProfileId}>
              <Play className="mr-2 h-4 w-4" />
              Start Warming
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Site Dialog */}
      <Dialog open={deleteSiteDialogOpen} onOpenChange={setDeleteSiteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Warming Site</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this site?
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteSiteDialogOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDeleteSite}>
              Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
