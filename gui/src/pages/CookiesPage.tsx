import { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Cookie,
  Search,
  Upload,
  Download,
  Play,
  Eye,
  RefreshCw,
  FileJson,
} from 'lucide-react';
import { useProfiles, useProfileStatus, Profile } from '@/lib/api';
import { api } from '@/lib/axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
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
import { Label } from '@/components/ui/label';
import { ScrollArea } from '@/components/ui/scroll-area';
import { useToast } from '@/hooks/use-toast';

interface CookieData {
  name: string;
  value: string;
  domain: string;
  path: string;
  expires?: number;
  httpOnly?: boolean;
  secure?: boolean;
  sameSite?: string;
}

export function CookiesPage() {
  const navigate = useNavigate();
  const { toast } = useToast();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedProfileId, setSelectedProfileId] = useState<string | null>(null);
  const [cookies, setCookies] = useState<CookieData[]>([]);
  const [cookiesLoading, setCookiesLoading] = useState(false);
  const [viewDialogOpen, setViewDialogOpen] = useState(false);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [exportFormat, setExportFormat] = useState<'playwright' | 'netscape' | 'json'>('playwright');
  const [importProfileId, setImportProfileId] = useState<string>('');

  const { data: profilesData, isLoading } = useProfiles({ limit: 1000 });

  const filteredProfiles = (profilesData?.items || []).filter((profile) =>
    profile.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const fetchCookies = async (profileId: string) => {
    setCookiesLoading(true);
    try {
      const response = await api.get(`/profiles/${profileId}/cookies`);
      setCookies(response.data);
      setSelectedProfileId(profileId);
      setViewDialogOpen(true);
    } catch (error: any) {
      if (error.status === 400) {
        toast({
          title: 'Profile not running',
          description: 'Start the profile first to view cookies',
          variant: 'destructive',
        });
      } else {
        toast({
          title: 'Error',
          description: 'Failed to fetch cookies',
          variant: 'destructive',
        });
      }
    } finally {
      setCookiesLoading(false);
    }
  };

  const handleExportCookies = async (profileId: string) => {
    try {
      const formData = new FormData();
      formData.append('format', exportFormat);

      const response = await api.post(`/profiles/${profileId}/cookies/export`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      toast({
        title: 'Cookies exported',
        description: `Exported ${response.data.cookies_count} cookies to ${response.data.export_path}`,
      });
    } catch (error: any) {
      if (error.status === 400) {
        toast({
          title: 'Profile not running',
          description: 'Start the profile first to export cookies',
          variant: 'destructive',
        });
      } else {
        toast({
          title: 'Error',
          description: 'Failed to export cookies',
          variant: 'destructive',
        });
      }
    }
  };

  const handleImportClick = (profileId: string) => {
    setImportProfileId(profileId);
    setImportDialogOpen(true);
  };

  const handleFileImport = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file || !importProfileId) return;

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('merge', 'true');
      formData.append('format', 'auto');

      const response = await api.post(`/profiles/${importProfileId}/cookies/import`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      toast({
        title: 'Cookies imported',
        description: `Imported ${response.data.imported} cookies${response.data.failed > 0 ? `, ${response.data.failed} failed` : ''}`,
      });

      setImportDialogOpen(false);
    } catch (error: any) {
      if (error.status === 400) {
        toast({
          title: 'Profile not running',
          description: 'Start the profile first to import cookies',
          variant: 'destructive',
        });
      } else {
        toast({
          title: 'Error',
          description: 'Failed to import cookies',
          variant: 'destructive',
        });
      }
    }

    // Reset file input
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const getProfileName = (profileId: string) => {
    return profilesData?.items.find((p) => p.id === profileId)?.name || 'Unknown';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <p className="text-muted-foreground">
            View, import, and export cookies from running browser profiles
          </p>
        </div>
      </div>

      {/* Search */}
      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search profiles..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="pl-8"
        />
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Profiles</CardTitle>
            <Cookie className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{profilesData?.total || 0}</div>
            <p className="text-xs text-muted-foreground">
              Available for cookie management
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Export Format</CardTitle>
            <FileJson className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <Select value={exportFormat} onValueChange={(v: any) => setExportFormat(v)}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="playwright">Playwright (JSON)</SelectItem>
                <SelectItem value="json">Plain JSON</SelectItem>
                <SelectItem value="netscape">Netscape (TXT)</SelectItem>
              </SelectContent>
            </Select>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Quick Actions</CardTitle>
            <RefreshCw className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Start a profile to manage its cookies
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Profiles Table */}
      <Card>
        <CardHeader>
          <CardTitle>Profile Cookies</CardTitle>
          <CardDescription>
            Profiles must be running to view, import, or export cookies
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Profile</TableHead>
                <TableHead>Group</TableHead>
                <TableHead>Tags</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {isLoading ? (
                <TableRow>
                  <TableCell colSpan={4} className="text-center py-8">
                    Loading profiles...
                  </TableCell>
                </TableRow>
              ) : filteredProfiles.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={4} className="text-center py-8">
                    {searchQuery
                      ? 'No profiles found matching your search.'
                      : 'No profiles found. Create a profile first.'}
                  </TableCell>
                </TableRow>
              ) : (
                filteredProfiles.map((profile) => (
                  <ProfileCookieRow
                    key={profile.id}
                    profile={profile}
                    onViewCookies={() => fetchCookies(profile.id)}
                    onExportCookies={() => handleExportCookies(profile.id)}
                    onImportCookies={() => handleImportClick(profile.id)}
                    onNavigate={() => navigate(`/profiles/${profile.id}`)}
                    isLoading={cookiesLoading && selectedProfileId === profile.id}
                  />
                ))
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* View Cookies Dialog */}
      <Dialog open={viewDialogOpen} onOpenChange={setViewDialogOpen}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>Cookies - {getProfileName(selectedProfileId || '')}</DialogTitle>
            <DialogDescription>
              {cookies.length} cookies found
            </DialogDescription>
          </DialogHeader>
          <ScrollArea className="h-96">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Domain</TableHead>
                  <TableHead>Value</TableHead>
                  <TableHead>Flags</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {cookies.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={4} className="text-center py-8">
                      No cookies found
                    </TableCell>
                  </TableRow>
                ) : (
                  cookies.map((cookie, idx) => (
                    <TableRow key={`${cookie.domain}-${cookie.name}-${idx}`}>
                      <TableCell className="font-medium">{cookie.name}</TableCell>
                      <TableCell>
                        <code className="text-xs bg-muted px-1 py-0.5 rounded">
                          {cookie.domain}
                        </code>
                      </TableCell>
                      <TableCell>
                        <span className="text-xs truncate max-w-[200px] block">
                          {cookie.value.length > 50
                            ? `${cookie.value.substring(0, 50)}...`
                            : cookie.value}
                        </span>
                      </TableCell>
                      <TableCell>
                        <div className="flex gap-1">
                          {cookie.httpOnly && (
                            <Badge variant="outline" className="text-xs">
                              HttpOnly
                            </Badge>
                          )}
                          {cookie.secure && (
                            <Badge variant="outline" className="text-xs">
                              Secure
                            </Badge>
                          )}
                          {cookie.sameSite && (
                            <Badge variant="outline" className="text-xs">
                              {cookie.sameSite}
                            </Badge>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </ScrollArea>
          <DialogFooter>
            <Button variant="outline" onClick={() => setViewDialogOpen(false)}>
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Import Cookies Dialog */}
      <Dialog open={importDialogOpen} onOpenChange={setImportDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Import Cookies</DialogTitle>
            <DialogDescription>
              Import cookies to {getProfileName(importProfileId)}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Cookie File</Label>
              <Input
                ref={fileInputRef}
                type="file"
                accept=".json,.txt"
                onChange={handleFileImport}
              />
              <p className="text-xs text-muted-foreground">
                Supports Playwright JSON, plain JSON array, or Netscape format
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setImportDialogOpen(false)}>
              Cancel
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

// Separate component to handle individual profile status
function ProfileCookieRow({
  profile,
  onViewCookies,
  onExportCookies,
  onImportCookies,
  onNavigate,
  isLoading,
}: {
  profile: Profile;
  onViewCookies: () => void;
  onExportCookies: () => void;
  onImportCookies: () => void;
  onNavigate: () => void;
  isLoading: boolean;
}) {
  const { data: status } = useProfileStatus(profile.id, {
    enabled: true,
    refetchInterval: 10000,
  });

  const isRunning = status?.status === 'running';

  return (
    <TableRow>
      <TableCell>
        <button
          className="font-medium hover:underline"
          onClick={onNavigate}
        >
          {profile.name}
        </button>
        <div className="flex items-center gap-1 mt-1">
          {isRunning ? (
            <Badge variant="default" className="text-xs">
              <Play className="mr-1 h-3 w-3" />
              Running
            </Badge>
          ) : (
            <Badge variant="secondary" className="text-xs">
              Stopped
            </Badge>
          )}
        </div>
      </TableCell>
      <TableCell>
        {profile.group_name || <span className="text-muted-foreground">-</span>}
      </TableCell>
      <TableCell>
        <div className="flex flex-wrap gap-1">
          {(profile.tags || []).slice(0, 3).map((tag) => (
            <Badge key={tag} variant="outline" className="text-xs">
              {tag}
            </Badge>
          ))}
          {(profile.tags || []).length > 3 && (
            <Badge variant="outline" className="text-xs">
              +{profile.tags!.length - 3}
            </Badge>
          )}
        </div>
      </TableCell>
      <TableCell className="text-right">
        <div className="flex items-center justify-end gap-1">
          <Button
            variant="ghost"
            size="icon"
            onClick={onViewCookies}
            disabled={!isRunning || isLoading}
            title={isRunning ? 'View cookies' : 'Profile must be running'}
          >
            <Eye className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={onExportCookies}
            disabled={!isRunning}
            title={isRunning ? 'Export cookies' : 'Profile must be running'}
          >
            <Download className="h-4 w-4" />
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={onImportCookies}
            disabled={!isRunning}
            title={isRunning ? 'Import cookies' : 'Profile must be running'}
          >
            <Upload className="h-4 w-4" />
          </Button>
        </div>
      </TableCell>
    </TableRow>
  );
}
