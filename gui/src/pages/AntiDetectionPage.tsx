import { useState } from 'react';
import {
  useAntiDetectionPolicies,
  useAntiDetectionPresets,
  useCreateAntiDetectionPolicy,
  useUpdateAntiDetectionPolicy,
  useDeleteAntiDetectionPolicy,
  useTestAntiDetection,
  AntiDetectionPolicy,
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
  Shield,
  Plus,
  MoreHorizontal,
  Pencil,
  Trash2,
  Play,
  Search,
  RefreshCw,
} from 'lucide-react';

export function AntiDetectionPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedPolicy, setSelectedPolicy] = useState<AntiDetectionPolicy | null>(null);
  const [newPolicyName, setNewPolicyName] = useState('');
  const [newPolicyPreset, setNewPolicyPreset] = useState('balanced');
  const [newPolicyEnabled, setNewPolicyEnabled] = useState(true);

  const { data: policiesData, isLoading, refetch } = useAntiDetectionPolicies();
  const { data: presetsData } = useAntiDetectionPresets();
  // Ensure presets is always an array
  const presets = Array.isArray(presetsData) ? presetsData : [];
  const createPolicy = useCreateAntiDetectionPolicy();
  const updatePolicy = useUpdateAntiDetectionPolicy();
  const deletePolicy = useDeleteAntiDetectionPolicy();
  const testAntiDetection = useTestAntiDetection();

  const policies = policiesData?.items || [];
  const filteredPolicies = policies.filter((policy) =>
    policy.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleCreatePolicy = async () => {
    try {
      await createPolicy.mutateAsync({
        name: newPolicyName,
        preset: newPolicyPreset,
        enabled: newPolicyEnabled,
      });
      setCreateDialogOpen(false);
      setNewPolicyName('');
      setNewPolicyPreset('balanced');
      setNewPolicyEnabled(true);
    } catch (error) {
      console.error('Failed to create policy:', error);
    }
  };

  const handleUpdatePolicy = async () => {
    if (!selectedPolicy) return;
    try {
      await updatePolicy.mutateAsync({
        policyId: selectedPolicy.id,
        data: {
          name: selectedPolicy.name,
          enabled: selectedPolicy.enabled,
          aggressiveness: selectedPolicy.aggressiveness,
        },
      });
      setEditDialogOpen(false);
      setSelectedPolicy(null);
    } catch (error) {
      console.error('Failed to update policy:', error);
    }
  };

  const handleDeletePolicy = async () => {
    if (!selectedPolicy) return;
    try {
      await deletePolicy.mutateAsync(selectedPolicy.id);
      setDeleteDialogOpen(false);
      setSelectedPolicy(null);
    } catch (error) {
      console.error('Failed to delete policy:', error);
    }
  };

  const handleTestPolicy = async (_policyId: string) => {
    try {
      const result = await testAntiDetection.mutateAsync({ profile_id: undefined });
      console.log('Test result:', result);
      alert('Anti-detection test completed. Check console for results.');
    } catch (error) {
      console.error('Test failed:', error);
    }
  };

  const getAggressivenessBadge = (level: string) => {
    const variants: Record<string, 'default' | 'secondary' | 'destructive'> = {
      qa: 'secondary',
      balanced: 'default',
      aggressive: 'destructive',
    };
    return <Badge variant={variants[level] || 'default'}>{level}</Badge>;
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Anti-Detection Policies</h1>
          <p className="text-muted-foreground">
            Manage fingerprint protection policies for your browser profiles
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button onClick={() => setCreateDialogOpen(true)}>
            <Plus className="mr-2 h-4 w-4" />
            New Policy
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Policies</CardTitle>
              <CardDescription>
                {policies.length} total policies
              </CardDescription>
            </div>
            <div className="relative w-64">
              <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                id="search-policies"
                name="search-policies"
                placeholder="Search policies..."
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
          ) : filteredPolicies.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Shield className="h-12 w-12 text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium">No policies found</h3>
              <p className="text-muted-foreground">
                {searchQuery ? 'Try a different search term' : 'Create your first anti-detection policy'}
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Aggressiveness</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Techniques</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="w-[70px]"></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredPolicies.map((policy) => (
                  <TableRow key={policy.id}>
                    <TableCell className="font-medium">{policy.name}</TableCell>
                    <TableCell>{getAggressivenessBadge(policy.aggressiveness)}</TableCell>
                    <TableCell>
                      <Badge variant={policy.enabled ? 'default' : 'secondary'}>
                        {policy.enabled ? 'Enabled' : 'Disabled'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {Object.keys(policy.techniques || {}).length} configured
                    </TableCell>
                    <TableCell>
                      {new Date(policy.created_at * 1000).toLocaleDateString()}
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
                              setSelectedPolicy(policy);
                              setEditDialogOpen(true);
                            }}
                          >
                            <Pencil className="mr-2 h-4 w-4" />
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem onClick={() => handleTestPolicy(policy.id)}>
                            <Play className="mr-2 h-4 w-4" />
                            Test
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => {
                              setSelectedPolicy(policy);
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

      {/* Presets Overview */}
      <Card>
        <CardHeader>
          <CardTitle>Available Presets</CardTitle>
          <CardDescription>
            Quick-start configurations for different use cases
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-3">
            {presets?.map((preset) => (
              <Card key={preset.name} className="cursor-pointer hover:border-primary">
                <CardHeader className="pb-2">
                  <CardTitle className="text-lg capitalize">{preset.name}</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground">{preset.description}</p>
                  <Badge className="mt-2" variant="outline">
                    {preset.aggressiveness}
                  </Badge>
                </CardContent>
              </Card>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Create Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create Anti-Detection Policy</DialogTitle>
            <DialogDescription>
              Create a new policy from a preset configuration
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="name">Policy Name</Label>
              <Input
                id="name"
                value={newPolicyName}
                onChange={(e) => setNewPolicyName(e.target.value)}
                placeholder="My Policy"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="preset">Preset</Label>
              <Select value={newPolicyPreset} onValueChange={setNewPolicyPreset}>
                <SelectTrigger id="preset">
                  <SelectValue />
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
            <div className="flex items-center space-x-2">
              <Checkbox
                id="enabled"
                checked={newPolicyEnabled}
                onCheckedChange={(checked) => setNewPolicyEnabled(checked as boolean)}
              />
              <Label htmlFor="enabled">Enable policy immediately</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreatePolicy} disabled={!newPolicyName || createPolicy.isPending}>
              {createPolicy.isPending ? 'Creating...' : 'Create Policy'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Dialog */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Policy</DialogTitle>
            <DialogDescription>
              Update policy settings
            </DialogDescription>
          </DialogHeader>
          {selectedPolicy && (
            <div className="grid gap-4 py-4">
              <div className="grid gap-2">
                <Label htmlFor="edit-name">Policy Name</Label>
                <Input
                  id="edit-name"
                  value={selectedPolicy.name}
                  onChange={(e) =>
                    setSelectedPolicy({ ...selectedPolicy, name: e.target.value })
                  }
                />
              </div>
              <div className="grid gap-2">
                <Label htmlFor="edit-aggressiveness">Aggressiveness</Label>
                <Select
                  value={selectedPolicy.aggressiveness}
                  onValueChange={(value) =>
                    setSelectedPolicy({ ...selectedPolicy, aggressiveness: value })
                  }
                >
                  <SelectTrigger id="edit-aggressiveness">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="qa">QA (Low)</SelectItem>
                    <SelectItem value="balanced">Balanced (Medium)</SelectItem>
                    <SelectItem value="aggressive">Aggressive (High)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="flex items-center space-x-2">
                <Checkbox
                  id="edit-enabled"
                  checked={selectedPolicy.enabled}
                  onCheckedChange={(checked) =>
                    setSelectedPolicy({ ...selectedPolicy, enabled: checked as boolean })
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
            <Button onClick={handleUpdatePolicy} disabled={updatePolicy.isPending}>
              {updatePolicy.isPending ? 'Saving...' : 'Save Changes'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Policy</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete "{selectedPolicy?.name}"? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDeletePolicy} disabled={deletePolicy.isPending}>
              {deletePolicy.isPending ? 'Deleting...' : 'Delete Policy'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
