import { useState } from 'react';
import {
  Globe,
  Search,
  Plus,
  Trash2,
  Edit,
  Shield,
  CheckCircle,
  XCircle,
  Play,
  RefreshCw,
  MoreHorizontal,
} from 'lucide-react';
import {
  useProxies,
  useCreateProxy,
  useUpdateProxy,
  useDeleteProxy,
  useTestProxy,
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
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

interface ProxyFormData {
  name: string;
  type: 'http' | 'https' | 'socks4' | 'socks5';
  host: string;
  port: string;
  username: string;
  password: string;
  group_name: string;
}

const defaultFormData: ProxyFormData = {
  name: '',
  type: 'http',
  host: '',
  port: '',
  username: '',
  password: '',
  group_name: '',
};

export function ProxiesPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedProxyId, setSelectedProxyId] = useState<string | null>(null);
  const [formData, setFormData] = useState<ProxyFormData>(defaultFormData);
  const [testingProxyId, setTestingProxyId] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, { success: boolean; ms?: number; error?: string }>>({});

  const { data: proxiesData, isLoading, refetch } = useProxies();
  const createProxy = useCreateProxy();
  const updateProxy = useUpdateProxy();
  const deleteProxy = useDeleteProxy();
  const testProxy = useTestProxy();

  const proxies = proxiesData?.items || [];
  const filteredProxies = proxies.filter((proxy) => {
    const searchLower = searchQuery.toLowerCase();
    return (
      proxy.name.toLowerCase().includes(searchLower) ||
      proxy.host.toLowerCase().includes(searchLower) ||
      (proxy.group_name && proxy.group_name.toLowerCase().includes(searchLower))
    );
  });

  // Group by type for stats
  const proxyTypeCount = proxies.reduce((acc, p) => {
    acc[p.type] = (acc[p.type] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const handleCreateProxy = async () => {
    if (!formData.name || !formData.host || !formData.port) return;

    try {
      await createProxy.mutateAsync({
        name: formData.name,
        type: formData.type,
        host: formData.host,
        port: parseInt(formData.port),
        username: formData.username || undefined,
        password: formData.password || undefined,
        group_name: formData.group_name || undefined,
      });
      setCreateDialogOpen(false);
      setFormData(defaultFormData);
    } catch (error) {
      console.error('Failed to create proxy:', error);
    }
  };

  const handleEditProxy = (proxyId: string) => {
    const proxy = proxies.find((p) => p.id === proxyId);
    if (proxy) {
      setSelectedProxyId(proxyId);
      setFormData({
        name: proxy.name,
        type: proxy.type as ProxyFormData['type'],
        host: proxy.host,
        port: proxy.port.toString(),
        username: proxy.username || '',
        password: proxy.password || '',
        group_name: proxy.group_name || '',
      });
      setEditDialogOpen(true);
    }
  };

  const handleUpdateProxy = async () => {
    if (!selectedProxyId || !formData.name || !formData.host || !formData.port) return;

    try {
      await updateProxy.mutateAsync({
        proxyId: selectedProxyId,
        data: {
          name: formData.name,
          type: formData.type,
          host: formData.host,
          port: parseInt(formData.port),
          username: formData.username || undefined,
          password: formData.password || undefined,
          group_name: formData.group_name || undefined,
        },
      });
      setEditDialogOpen(false);
      setSelectedProxyId(null);
      setFormData(defaultFormData);
    } catch (error) {
      console.error('Failed to update proxy:', error);
    }
  };

  const handleDeleteProxy = async () => {
    if (!selectedProxyId) return;

    try {
      await deleteProxy.mutateAsync(selectedProxyId);
      setDeleteDialogOpen(false);
      setSelectedProxyId(null);
    } catch (error) {
      console.error('Failed to delete proxy:', error);
    }
  };

  const handleTestProxy = async (proxyId: string) => {
    setTestingProxyId(proxyId);
    try {
      const result = await testProxy.mutateAsync(proxyId);
      setTestResults((prev) => ({
        ...prev,
        [proxyId]: {
          success: result.success,
          ms: result.latency_ms,
          error: result.error ?? undefined,
        },
      }));
    } catch (error) {
      setTestResults((prev) => ({
        ...prev,
        [proxyId]: { success: false, error: 'Test failed' },
      }));
    } finally {
      setTestingProxyId(null);
    }
  };

  const getProxyTypeBadge = (type: string) => {
    const variants: Record<string, 'default' | 'secondary' | 'outline'> = {
      http: 'outline',
      https: 'default',
      socks4: 'secondary',
      socks5: 'secondary',
    };
    return <Badge variant={variants[type] || 'outline'}>{type.toUpperCase()}</Badge>;
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Proxies</h1>
          <p className="text-muted-foreground">
            Manage your proxy servers for browser profiles
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button onClick={() => setCreateDialogOpen(true)}>
            <Plus className="mr-2 h-4 w-4" />
            Add Proxy
          </Button>
        </div>
      </div>

      {/* Search */}
      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search proxies..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="pl-8"
        />
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Proxies</CardTitle>
            <Globe className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{proxiesData?.total || 0}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">HTTP/HTTPS</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {(proxyTypeCount['http'] || 0) + (proxyTypeCount['https'] || 0)}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">SOCKS</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {(proxyTypeCount['socks4'] || 0) + (proxyTypeCount['socks5'] || 0)}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Working</CardTitle>
            <CheckCircle className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {proxies.filter((p) => p.last_test_result === 'success').length}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Proxies Table */}
      <Card>
        <CardHeader>
          <CardTitle>Proxy Servers</CardTitle>
          <CardDescription>
            Configure and test your proxy servers
          </CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : filteredProxies.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Globe className="h-12 w-12 text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium">No proxies found</h3>
              <p className="text-muted-foreground">
                {searchQuery
                  ? 'No proxies match your search.'
                  : 'Add your first proxy to get started.'}
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Host</TableHead>
                  <TableHead>Port</TableHead>
                  <TableHead>Auth</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="w-[100px]">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredProxies.map((proxy) => (
                  <TableRow key={proxy.id}>
                    <TableCell>
                      <div>
                        <div className="font-medium">{proxy.name}</div>
                        {proxy.group_name && (
                          <div className="text-xs text-muted-foreground">
                            {proxy.group_name}
                          </div>
                        )}
                      </div>
                    </TableCell>
                    <TableCell>{getProxyTypeBadge(proxy.type)}</TableCell>
                    <TableCell className="font-mono text-sm">{proxy.host}</TableCell>
                    <TableCell className="font-mono text-sm">{proxy.port}</TableCell>
                    <TableCell>
                      {proxy.username ? (
                        <Badge variant="secondary">
                          <CheckCircle className="mr-1 h-3 w-3" />
                          Yes
                        </Badge>
                      ) : (
                        <span className="text-muted-foreground">No</span>
                      )}
                    </TableCell>
                    <TableCell>
                      {testResults[proxy.id] ? (
                        testResults[proxy.id].success ? (
                          <Badge variant="default" className="bg-green-500">
                            <CheckCircle className="mr-1 h-3 w-3" />
                            {testResults[proxy.id].ms}ms
                          </Badge>
                        ) : (
                          <Badge variant="destructive">
                            <XCircle className="mr-1 h-3 w-3" />
                            Failed
                          </Badge>
                        )
                      ) : proxy.last_test_result ? (
                        proxy.last_test_result === 'success' ? (
                          <Badge variant="outline" className="text-green-500">
                            Working
                          </Badge>
                        ) : (
                          <Badge variant="outline" className="text-destructive">
                            Failed
                          </Badge>
                        )
                      ) : (
                        <span className="text-muted-foreground">Not tested</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => handleTestProxy(proxy.id)}
                          disabled={testingProxyId === proxy.id}
                        >
                          {testingProxyId === proxy.id ? (
                            <RefreshCw className="h-4 w-4 animate-spin" />
                          ) : (
                            <Play className="h-4 w-4" />
                          )}
                        </Button>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end">
                            <DropdownMenuItem onClick={() => handleEditProxy(proxy.id)}>
                              <Edit className="mr-2 h-4 w-4" />
                              Edit
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              className="text-destructive"
                              onClick={() => {
                                setSelectedProxyId(proxy.id);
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

      {/* Create Proxy Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add Proxy</DialogTitle>
            <DialogDescription>
              Add a new proxy server to your collection
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="name">Name</Label>
              <Input
                id="name"
                placeholder="My Proxy"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="type">Type</Label>
                <Select
                  value={formData.type}
                  onValueChange={(value) => setFormData({ ...formData, type: value as ProxyFormData['type'] })}
                >
                  <SelectTrigger id="type">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="http">HTTP</SelectItem>
                    <SelectItem value="https">HTTPS</SelectItem>
                    <SelectItem value="socks4">SOCKS4</SelectItem>
                    <SelectItem value="socks5">SOCKS5</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="group">Group (optional)</Label>
                <Input
                  id="group"
                  placeholder="residential"
                  value={formData.group_name}
                  onChange={(e) => setFormData({ ...formData, group_name: e.target.value })}
                />
              </div>
            </div>
            <div className="grid grid-cols-3 gap-4">
              <div className="col-span-2 space-y-2">
                <Label htmlFor="host">Host</Label>
                <Input
                  id="host"
                  placeholder="proxy.example.com"
                  value={formData.host}
                  onChange={(e) => setFormData({ ...formData, host: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="port">Port</Label>
                <Input
                  id="port"
                  type="number"
                  placeholder="8080"
                  value={formData.port}
                  onChange={(e) => setFormData({ ...formData, port: e.target.value })}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="username">Username (optional)</Label>
                <Input
                  id="username"
                  placeholder="username"
                  value={formData.username}
                  onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="password">Password (optional)</Label>
                <Input
                  id="password"
                  type="password"
                  placeholder="password"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleCreateProxy}
              disabled={!formData.name || !formData.host || !formData.port || createProxy.isPending}
            >
              {createProxy.isPending ? 'Creating...' : 'Add Proxy'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Proxy Dialog */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Proxy</DialogTitle>
            <DialogDescription>
              Update proxy server configuration
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="edit-name">Name</Label>
              <Input
                id="edit-name"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="edit-type">Type</Label>
                <Select
                  value={formData.type}
                  onValueChange={(value) => setFormData({ ...formData, type: value as ProxyFormData['type'] })}
                >
                  <SelectTrigger id="edit-type">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="http">HTTP</SelectItem>
                    <SelectItem value="https">HTTPS</SelectItem>
                    <SelectItem value="socks4">SOCKS4</SelectItem>
                    <SelectItem value="socks5">SOCKS5</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="edit-group">Group</Label>
                <Input
                  id="edit-group"
                  value={formData.group_name}
                  onChange={(e) => setFormData({ ...formData, group_name: e.target.value })}
                />
              </div>
            </div>
            <div className="grid grid-cols-3 gap-4">
              <div className="col-span-2 space-y-2">
                <Label htmlFor="edit-host">Host</Label>
                <Input
                  id="edit-host"
                  value={formData.host}
                  onChange={(e) => setFormData({ ...formData, host: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="edit-port">Port</Label>
                <Input
                  id="edit-port"
                  type="number"
                  value={formData.port}
                  onChange={(e) => setFormData({ ...formData, port: e.target.value })}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="edit-username">Username</Label>
                <Input
                  id="edit-username"
                  value={formData.username}
                  onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="edit-password">Password</Label>
                <Input
                  id="edit-password"
                  type="password"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleUpdateProxy}
              disabled={!formData.name || !formData.host || !formData.port || updateProxy.isPending}
            >
              {updateProxy.isPending ? 'Saving...' : 'Save Changes'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Proxy Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Proxy</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete this proxy? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteProxy}
              disabled={deleteProxy.isPending}
            >
              {deleteProxy.isPending ? 'Deleting...' : 'Delete'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
