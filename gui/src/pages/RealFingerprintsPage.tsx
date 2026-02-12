import { useState } from 'react';
import {
  Fingerprint,
  Search,
  Plus,
  Trash2,
  Upload,
  Download,
  RefreshCw,
  MoreHorizontal,
  LinkIcon,
  Unlink,
  BarChart3,
  Monitor,
  Globe,
  Shield,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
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
import { Switch } from '@/components/ui/switch';

// Types
interface RealFingerprint {
  id: string;
  name: string | null;
  platform: string;
  browser: string;
  browser_version: string | null;
  os_version: string | null;
  is_exclusive: boolean;
  reserved_by_profile_id: string | null;
  usage_count: number;
  source: string | null;
  created_at: number;
}

interface FingerprintStats {
  total: number;
  available: number;
  reserved: number;
  exclusive: number;
  by_platform: Record<string, number>;
  by_browser: Record<string, number>;
}

interface FingerprintFormData {
  platform: string;
  browser: string;
  fingerprint_json: string;
  name: string;
  browser_version: string;
  os_version: string;
  is_exclusive: boolean;
  source: string;
}

const defaultFormData: FingerprintFormData = {
  platform: 'windows',
  browser: 'chrome',
  fingerprint_json: '{}',
  name: '',
  browser_version: '',
  os_version: '',
  is_exclusive: false,
  source: '',
};

// Mock data - replace with actual API hooks
const useMockData = () => {
  const [fingerprints] = useState<RealFingerprint[]>([]);
  const [stats] = useState<FingerprintStats>({
    total: 0, available: 0, reserved: 0, exclusive: 0,
    by_platform: {}, by_browser: {},
  });
  return { fingerprints, stats, isLoading: false, refetch: () => {} };
};

export function RealFingerprintsPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [platformFilter, setPlatformFilter] = useState<string | null>(null);
  const [browserFilter, setBrowserFilter] = useState<string | null>(null);
  const [availableOnly, setAvailableOnly] = useState(false);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [assignDialogOpen, setAssignDialogOpen] = useState(false);
  const [selectedFingerprintId, setSelectedFingerprintId] = useState<string | null>(null);
  const [formData, setFormData] = useState<FingerprintFormData>(defaultFormData);
  const [bulkImportJson, setBulkImportJson] = useState('');
  const [assignProfileId, setAssignProfileId] = useState('');

  const { fingerprints, stats, isLoading, refetch } = useMockData();

  const filteredFingerprints = fingerprints.filter((fp) => {
    const matchesSearch = !searchQuery ||
      fp.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      fp.platform.toLowerCase().includes(searchQuery.toLowerCase()) ||
      fp.browser.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesPlatform = !platformFilter || fp.platform === platformFilter;
    const matchesBrowser = !browserFilter || fp.browser === browserFilter;
    const matchesAvailable = !availableOnly || !fp.reserved_by_profile_id;

    return matchesSearch && matchesPlatform && matchesBrowser && matchesAvailable;
  });

  const handleCreate = async () => {
    // TODO: Call API to create fingerprint
    console.log('Creating fingerprint:', formData);
    setCreateDialogOpen(false);
    setFormData(defaultFormData);
  };

  const handleBulkImport = async () => {
    // TODO: Call API to bulk import
    try {
      const fingerprints = JSON.parse(bulkImportJson);
      console.log('Importing fingerprints:', fingerprints);
      setImportDialogOpen(false);
      setBulkImportJson('');
    } catch (e) {
      console.error('Invalid JSON');
    }
  };

  const handleDelete = async () => {
    if (!selectedFingerprintId) return;
    // TODO: Call API to delete
    console.log('Deleting fingerprint:', selectedFingerprintId);
    setDeleteDialogOpen(false);
    setSelectedFingerprintId(null);
  };

  const handleAssign = async () => {
    if (!selectedFingerprintId || !assignProfileId) return;
    // TODO: Call API to assign
    console.log('Assigning fingerprint:', selectedFingerprintId, 'to profile:', assignProfileId);
    setAssignDialogOpen(false);
    setSelectedFingerprintId(null);
    setAssignProfileId('');
  };

  const handleRelease = async (fingerprintId: string) => {
    // TODO: Call API to release
    console.log('Releasing fingerprint:', fingerprintId);
  };

  const getPlatformBadge = (platform: string) => {
    const colors: Record<string, string> = {
      windows: 'bg-blue-100 text-blue-800',
      macos: 'bg-gray-100 text-gray-800',
      linux: 'bg-orange-100 text-orange-800',
      android: 'bg-green-100 text-green-800',
      ios: 'bg-purple-100 text-purple-800',
    };
    return (
      <Badge variant="outline" className={colors[platform] || ''}>
        {platform}
      </Badge>
    );
  };

  const getBrowserBadge = (browser: string) => {
    const colors: Record<string, string> = {
      chrome: 'bg-yellow-100 text-yellow-800',
      firefox: 'bg-orange-100 text-orange-800',
      safari: 'bg-blue-100 text-blue-800',
      edge: 'bg-cyan-100 text-cyan-800',
    };
    return (
      <Badge variant="outline" className={colors[browser] || ''}>
        {browser}
      </Badge>
    );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Real Fingerprints</h1>
          <p className="text-muted-foreground">
            Import and manage real device fingerprints for high-fidelity spoofing
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button variant="outline" onClick={() => setImportDialogOpen(true)}>
            <Upload className="mr-2 h-4 w-4" />
            Bulk Import
          </Button>
          <Button onClick={() => setCreateDialogOpen(true)}>
            <Plus className="mr-2 h-4 w-4" />
            Add Fingerprint
          </Button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Fingerprints</CardTitle>
            <Fingerprint className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Available</CardTitle>
            <Shield className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.available}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Reserved</CardTitle>
            <LinkIcon className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.reserved}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Exclusive</CardTitle>
            <BarChart3 className="h-4 w-4 text-purple-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.exclusive}</div>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search fingerprints..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-8"
          />
        </div>
        <Select
          value={platformFilter || 'all'}
          onValueChange={(v) => setPlatformFilter(v === 'all' ? null : v)}
        >
          <SelectTrigger className="w-[150px]">
            <Monitor className="mr-2 h-4 w-4" />
            <SelectValue placeholder="Platform" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Platforms</SelectItem>
            <SelectItem value="windows">Windows</SelectItem>
            <SelectItem value="macos">macOS</SelectItem>
            <SelectItem value="linux">Linux</SelectItem>
            <SelectItem value="android">Android</SelectItem>
            <SelectItem value="ios">iOS</SelectItem>
          </SelectContent>
        </Select>
        <Select
          value={browserFilter || 'all'}
          onValueChange={(v) => setBrowserFilter(v === 'all' ? null : v)}
        >
          <SelectTrigger className="w-[150px]">
            <Globe className="mr-2 h-4 w-4" />
            <SelectValue placeholder="Browser" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Browsers</SelectItem>
            <SelectItem value="chrome">Chrome</SelectItem>
            <SelectItem value="firefox">Firefox</SelectItem>
            <SelectItem value="safari">Safari</SelectItem>
            <SelectItem value="edge">Edge</SelectItem>
          </SelectContent>
        </Select>
        <div className="flex items-center space-x-2">
          <Switch
            id="available-only"
            checked={availableOnly}
            onCheckedChange={setAvailableOnly}
          />
          <Label htmlFor="available-only">Available only</Label>
        </div>
      </div>

      {/* Fingerprints Table */}
      <Card>
        <CardHeader>
          <CardTitle>Fingerprints Library</CardTitle>
          <CardDescription>
            {filteredFingerprints.length} fingerprints
          </CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : filteredFingerprints.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Fingerprint className="h-12 w-12 text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium">No fingerprints found</h3>
              <p className="text-muted-foreground">
                Import real device fingerprints to get started.
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name / Source</TableHead>
                  <TableHead>Platform</TableHead>
                  <TableHead>Browser</TableHead>
                  <TableHead>Version</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Usage</TableHead>
                  <TableHead className="w-[100px]">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredFingerprints.map((fp) => (
                  <TableRow key={fp.id}>
                    <TableCell>
                      <div>
                        <div className="font-medium">{fp.name || 'Unnamed'}</div>
                        {fp.source && (
                          <div className="text-xs text-muted-foreground">{fp.source}</div>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>{getPlatformBadge(fp.platform)}</TableCell>
                    <TableCell>{getBrowserBadge(fp.browser)}</TableCell>
                    <TableCell>
                      <span className="text-sm text-muted-foreground">
                        {fp.browser_version || '-'}
                      </span>
                    </TableCell>
                    <TableCell>
                      {fp.reserved_by_profile_id ? (
                        <Badge variant="secondary">
                          <LinkIcon className="mr-1 h-3 w-3" />
                          Assigned
                        </Badge>
                      ) : fp.is_exclusive ? (
                        <Badge variant="outline" className="text-purple-600">
                          Exclusive
                        </Badge>
                      ) : (
                        <Badge variant="outline" className="text-green-600">
                          Available
                        </Badge>
                      )}
                    </TableCell>
                    <TableCell>{fp.usage_count}x</TableCell>
                    <TableCell>
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon">
                            <MoreHorizontal className="h-4 w-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem onClick={() => {
                            setSelectedFingerprintId(fp.id);
                            setAssignDialogOpen(true);
                          }}>
                            <LinkIcon className="mr-2 h-4 w-4" />
                            Assign to Profile
                          </DropdownMenuItem>
                          {fp.reserved_by_profile_id && (
                            <DropdownMenuItem onClick={() => handleRelease(fp.id)}>
                              <Unlink className="mr-2 h-4 w-4" />
                              Release
                            </DropdownMenuItem>
                          )}
                          <DropdownMenuItem>
                            <Download className="mr-2 h-4 w-4" />
                            Export JSON
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => {
                              setSelectedFingerprintId(fp.id);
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
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Create Fingerprint Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Add Real Fingerprint</DialogTitle>
            <DialogDescription>
              Import a real device fingerprint for high-fidelity browser spoofing
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Platform</Label>
                <Select
                  value={formData.platform}
                  onValueChange={(v) => setFormData({ ...formData, platform: v })}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="windows">Windows</SelectItem>
                    <SelectItem value="macos">macOS</SelectItem>
                    <SelectItem value="linux">Linux</SelectItem>
                    <SelectItem value="android">Android</SelectItem>
                    <SelectItem value="ios">iOS</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Browser</Label>
                <Select
                  value={formData.browser}
                  onValueChange={(v) => setFormData({ ...formData, browser: v })}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="chrome">Chrome</SelectItem>
                    <SelectItem value="firefox">Firefox</SelectItem>
                    <SelectItem value="safari">Safari</SelectItem>
                    <SelectItem value="edge">Edge</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Name (optional)</Label>
                <Input
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  placeholder="e.g., Chrome 120 Windows 11"
                />
              </div>
              <div className="space-y-2">
                <Label>Source (optional)</Label>
                <Input
                  value={formData.source}
                  onChange={(e) => setFormData({ ...formData, source: e.target.value })}
                  placeholder="e.g., browserleaks.com"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Browser Version</Label>
                <Input
                  value={formData.browser_version}
                  onChange={(e) => setFormData({ ...formData, browser_version: e.target.value })}
                  placeholder="e.g., 120.0.6099.109"
                />
              </div>
              <div className="space-y-2">
                <Label>OS Version</Label>
                <Input
                  value={formData.os_version}
                  onChange={(e) => setFormData({ ...formData, os_version: e.target.value })}
                  placeholder="e.g., Windows 11 22H2"
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Fingerprint JSON</Label>
              <Textarea
                value={formData.fingerprint_json}
                onChange={(e) => setFormData({ ...formData, fingerprint_json: e.target.value })}
                placeholder='{"canvas": {...}, "webgl": {...}, "fonts": [...]}'
                className="font-mono text-sm"
                rows={8}
              />
            </div>
            <div className="flex items-center space-x-2">
              <Switch
                id="is-exclusive"
                checked={formData.is_exclusive}
                onCheckedChange={(checked) => setFormData({ ...formData, is_exclusive: checked })}
              />
              <Label htmlFor="is-exclusive">Exclusive (only one profile can use this fingerprint)</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreate}>
              Add Fingerprint
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Bulk Import Dialog */}
      <Dialog open={importDialogOpen} onOpenChange={setImportDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Bulk Import Fingerprints</DialogTitle>
            <DialogDescription>
              Import multiple fingerprints from a JSON array
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Fingerprints JSON Array</Label>
              <Textarea
                value={bulkImportJson}
                onChange={(e) => setBulkImportJson(e.target.value)}
                placeholder='[{"platform": "windows", "browser": "chrome", "fingerprint_json": {...}}, ...]'
                className="font-mono text-sm"
                rows={12}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setImportDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleBulkImport}>
              <Upload className="mr-2 h-4 w-4" />
              Import
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Assign Dialog */}
      <Dialog open={assignDialogOpen} onOpenChange={setAssignDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Assign to Profile</DialogTitle>
            <DialogDescription>
              Assign this fingerprint to a browser profile
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Profile ID</Label>
              <Input
                value={assignProfileId}
                onChange={(e) => setAssignProfileId(e.target.value)}
                placeholder="Enter profile ID"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setAssignDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleAssign} disabled={!assignProfileId}>
              Assign
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Fingerprint</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this fingerprint? This action cannot be undone.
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
