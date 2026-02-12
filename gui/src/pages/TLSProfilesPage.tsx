import { useState } from 'react';
import {
  useTLSProfiles,
  useCreateTLSProfile,
  useUpdateTLSProfile,
  useDeleteTLSProfile,
  useTestTLSProfile,
  TLSProfile,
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
  Lock,
  Plus,
  MoreHorizontal,
  Pencil,
  Trash2,
  Play,
  Search,
  RefreshCw,
  CheckCircle,
  XCircle,
  Fingerprint,
} from 'lucide-react';

export function TLSProfilesPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedProfile, setSelectedProfile] = useState<TLSProfile | null>(null);
  const [newProfileName, setNewProfileName] = useState('');
  const [newProfileJA3, setNewProfileJA3] = useState('');
  const [newProfileCiphers, setNewProfileCiphers] = useState('');
  const [testingProfile, setTestingProfile] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ profileId: string; success: boolean; ja3?: string } | null>(null);

  const { data: profilesData, isLoading, refetch } = useTLSProfiles();
  const createProfile = useCreateTLSProfile();
  const updateProfile = useUpdateTLSProfile();
  const deleteProfile = useDeleteTLSProfile();
  const testProfile = useTestTLSProfile();

  const profiles = profilesData?.items || [];
  const filteredProfiles = profiles.filter((profile) =>
    profile.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleCreateProfile = async () => {
    try {
      await createProfile.mutateAsync({
        name: newProfileName,
        ja3_string: newProfileJA3 || null,
        cipher_suites: newProfileCiphers.split(',').map((s) => s.trim()).filter(Boolean),
        extensions: [],
        curves: [],
      });
      setCreateDialogOpen(false);
      resetCreateForm();
    } catch (error) {
      console.error('Failed to create TLS profile:', error);
    }
  };

  const handleUpdateProfile = async () => {
    if (!selectedProfile) return;
    try {
      await updateProfile.mutateAsync({
        profileId: selectedProfile.id,
        data: {
          name: selectedProfile.name,
        },
      });
      setEditDialogOpen(false);
      setSelectedProfile(null);
    } catch (error) {
      console.error('Failed to update TLS profile:', error);
    }
  };

  const handleDeleteProfile = async () => {
    if (!selectedProfile) return;
    try {
      await deleteProfile.mutateAsync(selectedProfile.id);
      setDeleteDialogOpen(false);
      setSelectedProfile(null);
    } catch (error) {
      console.error('Failed to delete TLS profile:', error);
    }
  };

  const handleTestProfile = async (profileId: string) => {
    setTestingProfile(profileId);
    setTestResult(null);
    try {
      const result = await testProfile.mutateAsync(profileId);
      setTestResult({
        profileId,
        success: result.success,
        ja3: result.ja3_fingerprint || undefined,
      });
    } catch (error) {
      setTestResult({ profileId, success: false });
    } finally {
      setTestingProfile(null);
    }
  };

  const resetCreateForm = () => {
    setNewProfileName('');
    setNewProfileJA3('');
    setNewProfileCiphers('');
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">TLS Profiles</h1>
          <p className="text-muted-foreground">
            Configure TLS/JA3 fingerprint profiles for network-level anti-detection
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4" />
          </Button>
          <Button onClick={() => setCreateDialogOpen(true)}>
            <Plus className="mr-2 h-4 w-4" />
            New Profile
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>TLS Profiles</CardTitle>
              <CardDescription>
                {profiles.length} configured profiles
              </CardDescription>
            </div>
            <div className="relative w-64">
              <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                id="search-tls-profiles"
                name="search-tls-profiles"
                placeholder="Search profiles..."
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
          ) : filteredProfiles.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Lock className="h-12 w-12 text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium">No TLS profiles found</h3>
              <p className="text-muted-foreground">
                Create a TLS profile to customize JA3 fingerprints
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>JA3 String</TableHead>
                  <TableHead>Cipher Suites</TableHead>
                  <TableHead>Test</TableHead>
                  <TableHead className="w-[70px]"></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredProfiles.map((profile) => (
                  <TableRow key={profile.id}>
                    <TableCell className="font-medium">
                      <div className="flex items-center gap-2">
                        <Fingerprint className="h-4 w-4 text-muted-foreground" />
                        {profile.name}
                      </div>
                    </TableCell>
                    <TableCell className="font-mono text-xs max-w-xs truncate">
                      {profile.ja3_string || '-'}
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">
                        {profile.cipher_suites?.length || 0} ciphers
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {testResult?.profileId === profile.id ? (
                        testResult.success ? (
                          <div className="flex items-center gap-1 text-green-600">
                            <CheckCircle className="h-4 w-4" />
                            <span className="text-xs font-mono truncate max-w-[100px]">
                              {testResult.ja3?.slice(0, 16)}...
                            </span>
                          </div>
                        ) : (
                          <XCircle className="h-4 w-4 text-destructive" />
                        )
                      ) : (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleTestProfile(profile.id)}
                          disabled={testingProfile === profile.id}
                        >
                          {testingProfile === profile.id ? (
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
                              setSelectedProfile(profile);
                              setEditDialogOpen(true);
                            }}
                          >
                            <Pencil className="mr-2 h-4 w-4" />
                            Edit
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => {
                              setSelectedProfile(profile);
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

      {/* Info Card */}
      <Card>
        <CardHeader>
          <CardTitle>About TLS Fingerprinting</CardTitle>
        </CardHeader>
        <CardContent className="prose prose-sm dark:prose-invert">
          <p className="text-muted-foreground">
            TLS fingerprinting (JA3) identifies clients based on how they initiate TLS connections.
            By customizing these profiles, you can make browser traffic appear to come from different
            client applications, helping avoid detection based on network-level fingerprinting.
          </p>
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            <div className="p-3 border rounded">
              <h4 className="font-medium">JA3 String</h4>
              <p className="text-xs text-muted-foreground">
                Hash of TLS Client Hello parameters
              </p>
            </div>
            <div className="p-3 border rounded">
              <h4 className="font-medium">Cipher Suites</h4>
              <p className="text-xs text-muted-foreground">
                Encryption algorithms offered by client
              </p>
            </div>
            <div className="p-3 border rounded">
              <h4 className="font-medium">Extensions</h4>
              <p className="text-xs text-muted-foreground">
                TLS extensions included in handshake
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Create Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Create TLS Profile</DialogTitle>
            <DialogDescription>
              Configure a custom TLS fingerprint profile
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="name">Profile Name</Label>
              <Input
                id="name"
                value={newProfileName}
                onChange={(e) => setNewProfileName(e.target.value)}
                placeholder="Chrome 120 Profile"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="ja3">JA3 String (optional)</Label>
              <Textarea
                id="ja3"
                value={newProfileJA3}
                onChange={(e) => setNewProfileJA3(e.target.value)}
                placeholder="769,47-53-5-10-49161-49162..."
                className="font-mono text-xs"
                rows={2}
              />
              <p className="text-xs text-muted-foreground">
                Leave empty to use browser defaults
              </p>
            </div>
            <div className="grid gap-2">
              <Label htmlFor="ciphers">Cipher Suites (comma-separated)</Label>
              <Textarea
                id="ciphers"
                value={newProfileCiphers}
                onChange={(e) => setNewProfileCiphers(e.target.value)}
                placeholder="TLS_AES_128_GCM_SHA256, TLS_AES_256_GCM_SHA384"
                className="font-mono text-xs"
                rows={3}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreateProfile} disabled={!newProfileName || createProfile.isPending}>
              {createProfile.isPending ? 'Creating...' : 'Create Profile'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Dialog */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit TLS Profile</DialogTitle>
            <DialogDescription>
              Update profile settings
            </DialogDescription>
          </DialogHeader>
          {selectedProfile && (
            <div className="grid gap-4 py-4">
              <div className="grid gap-2">
                <Label htmlFor="edit-name">Profile Name</Label>
                <Input
                  id="edit-name"
                  value={selectedProfile.name}
                  onChange={(e) =>
                    setSelectedProfile({ ...selectedProfile, name: e.target.value })
                  }
                />
              </div>
              <div className="grid gap-2">
                <Label>Current JA3 String</Label>
                <code className="p-2 bg-muted rounded text-xs break-all">
                  {selectedProfile.ja3_string || 'Not set'}
                </code>
              </div>
              <div className="grid gap-2">
                <Label>Cipher Suites ({selectedProfile.cipher_suites?.length || 0})</Label>
                <div className="p-2 bg-muted rounded text-xs max-h-24 overflow-auto">
                  {selectedProfile.cipher_suites?.join(', ') || 'None configured'}
                </div>
              </div>
            </div>
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleUpdateProfile} disabled={updateProfile.isPending}>
              {updateProfile.isPending ? 'Saving...' : 'Save Changes'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Dialog */}
      <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete TLS Profile</DialogTitle>
            <DialogDescription>
              Are you sure you want to delete "{selectedProfile?.name}"?
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDeleteProfile} disabled={deleteProfile.isPending}>
              {deleteProfile.isPending ? 'Deleting...' : 'Delete Profile'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
