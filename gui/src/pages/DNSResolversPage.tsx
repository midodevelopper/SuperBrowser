import { useState } from 'react';
import {
  useDNSResolvers,
  useDNSResolverPresets,
  useCreateDNSResolver,
  useCreateDNSResolverFromPreset,
  useUpdateDNSResolver,
  useDeleteDNSResolver,
  useTestDNSResolver,
  DNSResolver,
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
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Server,
  Plus,
  MoreHorizontal,
  Pencil,
  Trash2,
  Play,
  Search,
  RefreshCw,
  CheckCircle,
  XCircle,
} from 'lucide-react';

export function DNSResolversPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [createFromPresetDialogOpen, setCreateFromPresetDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedResolver, setSelectedResolver] = useState<DNSResolver | null>(null);
  const [newResolverName, setNewResolverName] = useState('');
  const [newResolverType, setNewResolverType] = useState('doh');
  const [newResolverServers, setNewResolverServers] = useState('');
  const [newResolverDohUrl, setNewResolverDohUrl] = useState('');
  const [selectedPreset, setSelectedPreset] = useState('');
  const [presetName, setPresetName] = useState('');
  const [testingResolver, setTestingResolver] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ resolverId: string; success: boolean; latency?: number } | null>(null);

  const { data: resolversData, isLoading, refetch } = useDNSResolvers();
  const { data: presetsData } = useDNSResolverPresets();
  // Ensure presets is always an array
  const presets = Array.isArray(presetsData) ? presetsData : [];
  const createResolver = useCreateDNSResolver();
  const createFromPreset = useCreateDNSResolverFromPreset();
  const updateResolver = useUpdateDNSResolver();
  const deleteResolver = useDeleteDNSResolver();
  const testResolver = useTestDNSResolver();

  const resolvers = resolversData?.items || [];
  const filteredResolvers = resolvers.filter((resolver) =>
    resolver.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleCreateResolver = async () => {
    try {
      await createResolver.mutateAsync({
        name: newResolverName,
        resolver_type: newResolverType,
        servers: newResolverServers.split(',').map((s) => s.trim()).filter(Boolean),
        doh_url: newResolverDohUrl || null,
        enabled: true,
      });
      setCreateDialogOpen(false);
      resetCreateForm();
    } catch (error) {
      console.error('Failed to create resolver:', error);
    }
  };

  const handleCreateFromPreset = async () => {
    try {
      await createFromPreset.mutateAsync({
        preset: selectedPreset,
        name: presetName,
      });
      setCreateFromPresetDialogOpen(false);
      setSelectedPreset('');
      setPresetName('');
    } catch (error) {
      console.error('Failed to create resolver from preset:', error);
    }
  };

  const handleUpdateResolver = async () => {
    if (!selectedResolver) return;
    try {
      await updateResolver.mutateAsync({
        resolverId: selectedResolver.id,
        data: {
          name: selectedResolver.name,
          enabled: selectedResolver.enabled,
        },
      });
      setEditDialogOpen(false);
      setSelectedResolver(null);
    } catch (error) {
      console.error('Failed to update resolver:', error);
    }
  };

  const handleDeleteResolver = async () => {
    if (!selectedResolver) return;
    try {
      await deleteResolver.mutateAsync(selectedResolver.id);
      setDeleteDialogOpen(false);
      setSelectedResolver(null);
    } catch (error) {
      console.error('Failed to delete resolver:', error);
    }
  };

  const handleTestResolver = async (resolverId: string) => {
    setTestingResolver(resolverId);
    setTestResult(null);
    try {
      const result = await testResolver.mutateAsync({ resolverId });
      setTestResult({
        resolverId,
        success: result.success,
        latency: result.latency_ms,
      });
    } catch (error) {
      setTestResult({ resolverId, success: false });
    } finally {
      setTestingResolver(null);
    }
  };

  const resetCreateForm = () => {
    setNewResolverName('');
    setNewResolverType('doh');
    setNewResolverServers('');
    setNewResolverDohUrl('');
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">DNS Resolvers</h1>
          <p className="text-muted-foreground">
            Configure DNS resolvers for per-profile DNS routing
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button variant="outline" onClick={() => setCreateFromPresetDialogOpen(true)}>
            From Preset
          </Button>
          <Button onClick={() => setCreateDialogOpen(true)}>
            <Plus className="mr-2 h-4 w-4" />
            New Resolver
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>DNS Resolvers</CardTitle>
              <CardDescription>
                {resolvers.length} configured resolvers
              </CardDescription>
            </div>
            <div className="relative w-64">
              <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                id="search-resolvers"
                name="search-resolvers"
                placeholder="Search resolvers..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-8"
                autoComplete="off"
              />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : filteredResolvers.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Server className="h-12 w-12 text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium">No DNS resolvers found</h3>
              <p className="text-muted-foreground">
                Create a resolver from a preset or configure a custom one
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Servers</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Test</TableHead>
                  <TableHead className="w-[70px]"></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredResolvers.map((resolver) => (
                  <TableRow key={resolver.id}>
                    <TableCell className="font-medium">{resolver.name}</TableCell>
                    <TableCell>
                      <Badge variant="outline">{resolver.resolver_type}</Badge>
                    </TableCell>
                    <TableCell className="max-w-xs truncate">
                      {resolver.doh_url || resolver.servers?.join(', ') || '-'}
                    </TableCell>
                    <TableCell>
                      <Badge variant={resolver.enabled ? 'default' : 'secondary'}>
                        {resolver.enabled ? 'Enabled' : 'Disabled'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {testResult?.resolverId === resolver.id ? (
                        testResult.success ? (
                          <div className="flex items-center gap-1 text-green-600">
                            <CheckCircle className="h-4 w-4" />
                            <span className="text-xs">{testResult.latency}ms</span>
                          </div>
                        ) : (
                          <XCircle className="h-4 w-4 text-destructive" />
                        )
                      ) : (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleTestResolver(resolver.id)}
                          disabled={testingResolver === resolver.id}
                        >
                          {testingResolver === resolver.id ? (
                            <RefreshCw className="h-4 w-4 animate-spin" />
                          ) : (
                            <Play className="h-4 w-4" />
                          )}
                        </Button>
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
                          <DropdownMenuItem
                            onClick={() => {
                              setSelectedResolver(resolver);
                              setEditDialogOpen(true);
                            }}
                          >
                            <Pencil className="mr-2 h-4 w-4" />
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => {
                              setSelectedResolver(resolver);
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

      {/* Presets Card */}
      {presets && presets.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Available Presets</CardTitle>
            <CardDescription>
              Pre-configured DNS resolver options
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 md:grid-cols-3">
              {presets.map((preset) => (
                <Card key={preset.name} className="cursor-pointer hover:border-primary" onClick={() => {
                  setSelectedPreset(preset.name);
                  setPresetName(`${preset.name} Resolver`);
                  setCreateFromPresetDialogOpen(true);
                }}>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-lg">{preset.name}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm text-muted-foreground">{preset.description}</p>
                    <Badge className="mt-2" variant="outline">
                      {preset.resolver_type}
                    </Badge>
                  </CardContent>
                </Card>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Create Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create DNS Resolver</DialogTitle>
            <DialogDescription>
              Configure a custom DNS resolver
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="name">Name</Label>
              <Input
                id="name"
                value={newResolverName}
                onChange={(e) => setNewResolverName(e.target.value)}
                placeholder="My DNS Resolver"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="type">Type</Label>
              <Select value={newResolverType} onValueChange={setNewResolverType}>
                <SelectTrigger id="type">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="doh">DNS over HTTPS (DoH)</SelectItem>
                  <SelectItem value="dot">DNS over TLS (DoT)</SelectItem>
                  <SelectItem value="plain">Plain DNS</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {newResolverType === 'doh' ? (
              <div className="grid gap-2">
                <Label htmlFor="doh-url">DoH URL</Label>
                <Input
                  id="doh-url"
                  value={newResolverDohUrl}
                  onChange={(e) => setNewResolverDohUrl(e.target.value)}
                  placeholder="https://dns.google/dns-query"
                />
              </div>
            ) : (
              <div className="grid gap-2">
                <Label htmlFor="servers">Servers (comma-separated)</Label>
                <Input
                  id="servers"
                  value={newResolverServers}
                  onChange={(e) => setNewResolverServers(e.target.value)}
                  placeholder="8.8.8.8, 8.8.4.4"
                />
              </div>
            )}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreateResolver} disabled={!newResolverName || createResolver.isPending}>
              {createResolver.isPending ? 'Creating...' : 'Create Resolver'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Create from Preset Dialog */}
      <Dialog open={createFromPresetDialogOpen} onOpenChange={setCreateFromPresetDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create from Preset</DialogTitle>
            <DialogDescription>
              Create a resolver from a pre-configured preset
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="preset">Preset</Label>
              <Select value={selectedPreset} onValueChange={setSelectedPreset}>
                <SelectTrigger>
                  <SelectValue placeholder="Select a preset" />
                </SelectTrigger>
                <SelectContent>
                  {presets?.map((preset) => (
                    <SelectItem key={preset.name} value={preset.name}>
                      {preset.name} - {preset.description}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid gap-2">
              <Label htmlFor="preset-name">Resolver Name</Label>
              <Input
                id="preset-name"
                value={presetName}
                onChange={(e) => setPresetName(e.target.value)}
                placeholder="My Cloudflare Resolver"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateFromPresetDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleCreateFromPreset}
              disabled={!selectedPreset || !presetName || createFromPreset.isPending}
            >
              {createFromPreset.isPending ? 'Creating...' : 'Create Resolver'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Dialog */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit DNS Resolver</DialogTitle>
            <DialogDescription>
              Update resolver settings
            </DialogDescription>
          </DialogHeader>
          {selectedResolver && (
            <div className="grid gap-4 py-4">
              <div className="grid gap-2">
                <Label htmlFor="edit-name">Name</Label>
                <Input
                  id="edit-name"
                  value={selectedResolver.name}
                  onChange={(e) =>
                    setSelectedResolver({ ...selectedResolver, name: e.target.value })
                  }
                />
              </div>
              <div className="flex items-center space-x-2">
                <Checkbox
                  id="edit-enabled"
                  checked={selectedResolver.enabled ?? false}
                  onCheckedChange={(checked) =>
                    setSelectedResolver({ ...selectedResolver, enabled: checked as boolean })
                  }
                />
                <Label htmlFor="edit-enabled">Enabled</Label>
              </div>
            </div>
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleUpdateResolver} disabled={updateResolver.isPending}>
              {updateResolver.isPending ? 'Saving...' : 'Save Changes'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete DNS Resolver</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete "{selectedResolver?.name}"?
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDeleteResolver} disabled={deleteResolver.isPending}>
              {deleteResolver.isPending ? 'Deleting...' : 'Delete Resolver'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
