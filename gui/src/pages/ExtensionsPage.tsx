import { useState } from 'react';
import {
  useExtensionPacks,
  useCreateExtensionPack,
  useUpdateExtensionPack,
  useDeleteExtensionPack,
  ExtensionPack,
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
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
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Badge } from '@/components/ui/badge';
import {
  Puzzle,
  Plus,
  MoreHorizontal,
  Pencil,
  Trash2,
  Search,
  RefreshCw,
  Package,
} from 'lucide-react';

export function ExtensionsPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedPack, setSelectedPack] = useState<ExtensionPack | null>(null);
  const [newPackName, setNewPackName] = useState('');
  const [newPackDescription, setNewPackDescription] = useState('');

  const { data: packsData, isLoading, refetch } = useExtensionPacks();
  const createPack = useCreateExtensionPack();
  const updatePack = useUpdateExtensionPack();
  const deletePack = useDeleteExtensionPack();

  const packs = packsData?.items || [];
  const filteredPacks = packs.filter((pack) =>
    pack.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleCreatePack = async () => {
    try {
      await createPack.mutateAsync({
        name: newPackName,
        description: newPackDescription || undefined,
        extensions: [],
      });
      setCreateDialogOpen(false);
      setNewPackName('');
      setNewPackDescription('');
    } catch (error) {
      console.error('Failed to create extension pack:', error);
    }
  };

  const handleUpdatePack = async () => {
    if (!selectedPack) return;
    try {
      await updatePack.mutateAsync({
        packId: selectedPack.id,
        data: {
          name: selectedPack.name,
          description: selectedPack.description,
        },
      });
      setEditDialogOpen(false);
      setSelectedPack(null);
    } catch (error) {
      console.error('Failed to update extension pack:', error);
    }
  };

  const handleDeletePack = async () => {
    if (!selectedPack) return;
    try {
      await deletePack.mutateAsync(selectedPack.id);
      setDeleteDialogOpen(false);
      setSelectedPack(null);
    } catch (error) {
      console.error('Failed to delete extension pack:', error);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Extension Packs</h1>
          <p className="text-muted-foreground">
            Manage browser extension packs for your profiles
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button onClick={() => setCreateDialogOpen(true)}>
            <Plus className="mr-2 h-4 w-4" />
            New Pack
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Extension Packs</CardTitle>
              <CardDescription>
                {packs.length} total packs
              </CardDescription>
            </div>
            <div className="relative w-64">
              <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search packs..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-8"
              />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <RefreshCw className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : filteredPacks.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Package className="h-12 w-12 text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium">No extension packs found</h3>
              <p className="text-muted-foreground">
                {searchQuery ? 'Try a different search term' : 'Create your first extension pack'}
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Description</TableHead>
                  <TableHead>Extensions</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="w-[70px]"></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredPacks.map((pack) => (
                  <TableRow key={pack.id}>
                    <TableCell className="font-medium">
                      <div className="flex items-center gap-2">
                        <Puzzle className="h-4 w-4 text-muted-foreground" />
                        {pack.name}
                      </div>
                    </TableCell>
                    <TableCell className="max-w-xs truncate">
                      {pack.description || '-'}
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">
                        {pack.extensions?.length || 0} extensions
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {new Date(pack.created_at * 1000).toLocaleDateString()}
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
                              setSelectedPack(pack);
                              setEditDialogOpen(true);
                            }}
                          >
                            <Pencil className="mr-2 h-4 w-4" />
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => {
                              setSelectedPack(pack);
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

      {/* Create Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create Extension Pack</DialogTitle>
            <DialogDescription>
              Create a new extension pack to attach to profiles
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="name">Pack Name</Label>
              <Input
                id="name"
                value={newPackName}
                onChange={(e) => setNewPackName(e.target.value)}
                placeholder="My Extension Pack"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="description">Description (optional)</Label>
              <Textarea
                id="description"
                value={newPackDescription}
                onChange={(e) => setNewPackDescription(e.target.value)}
                placeholder="Extensions for marketing automation..."
                rows={3}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreatePack} disabled={!newPackName || createPack.isPending}>
              {createPack.isPending ? 'Creating...' : 'Create Pack'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Dialog */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Extension Pack</DialogTitle>
            <DialogDescription>
              Update pack details
            </DialogDescription>
          </DialogHeader>
          {selectedPack && (
            <div className="grid gap-4 py-4">
              <div className="grid gap-2">
                <Label htmlFor="edit-name">Pack Name</Label>
                <Input
                  id="edit-name"
                  value={selectedPack.name}
                  onChange={(e) =>
                    setSelectedPack({ ...selectedPack, name: e.target.value })
                  }
                />
              </div>
              <div className="grid gap-2">
                <Label htmlFor="edit-description">Description</Label>
                <Textarea
                  id="edit-description"
                  value={selectedPack.description || ''}
                  onChange={(e) =>
                    setSelectedPack({ ...selectedPack, description: e.target.value })
                  }
                  rows={3}
                />
              </div>
              <div>
                <Label>Extensions ({selectedPack.extensions?.length || 0})</Label>
                <div className="mt-2 space-y-2">
                  {selectedPack.extensions?.map((ext, index) => (
                    <div key={index} className="flex items-center gap-2 p-2 border rounded">
                      <Puzzle className="h-4 w-4" />
                      <span className="text-sm">{ext.name}</span>
                      <Badge variant="outline" className="ml-auto">
                        {ext.enabled ? 'Enabled' : 'Disabled'}
                      </Badge>
                    </div>
                  ))}
                  {(!selectedPack.extensions || selectedPack.extensions.length === 0) && (
                    <p className="text-sm text-muted-foreground">No extensions in this pack</p>
                  )}
                </div>
              </div>
            </div>
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleUpdatePack} disabled={updatePack.isPending}>
              {updatePack.isPending ? 'Saving...' : 'Save Changes'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Extension Pack</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete "{selectedPack?.name}"? This will detach it from all profiles.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDeletePack} disabled={deletePack.isPending}>
              {deletePack.isPending ? 'Deleting...' : 'Delete Pack'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
