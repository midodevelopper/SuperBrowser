import { useState, useRef } from 'react';
import {
  useProfiles,
  useExportSession,
  useImportSession,
  useRestoreSession,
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
import { Checkbox } from '@/components/ui/checkbox';
import {
  Download,
  Upload,
  RotateCcw,
  RefreshCw,
  FolderOpen,
  FileArchive,
  CheckCircle,
  AlertCircle,
} from 'lucide-react';

export function SessionsPage() {
  const [exportDialogOpen, setExportDialogOpen] = useState(false);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [restoreDialogOpen, setRestoreDialogOpen] = useState(false);

  const [selectedProfileId, setSelectedProfileId] = useState('');
  const [includeUserDataDir, setIncludeUserDataDir] = useState(false);
  const [importFile, setImportFile] = useState<File | null>(null);
  const [restoreExportPath, setRestoreExportPath] = useState('');
  const [restoreProfileId, setRestoreProfileId] = useState('');

  const [lastExportPath, setLastExportPath] = useState<string | null>(null);
  const [lastImportedProfileId, setLastImportedProfileId] = useState<string | null>(null);
  const [operationStatus, setOperationStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [operationMessage, setOperationMessage] = useState('');

  const fileInputRef = useRef<HTMLInputElement>(null);

  const { data: profilesData } = useProfiles({ limit: 100 });
  const exportSession = useExportSession();
  const importSession = useImportSession();
  const restoreSession = useRestoreSession();

  const profiles = profilesData?.items || [];

  const handleExport = async () => {
    if (!selectedProfileId) return;

    setOperationStatus('idle');
    try {
      const result = await exportSession.mutateAsync({
        profile_id: selectedProfileId,
        include_user_data_dir: includeUserDataDir,
      });
      setLastExportPath(result.export_path);
      setOperationStatus('success');
      setOperationMessage(`Session exported to: ${result.export_path}`);
      setExportDialogOpen(false);
    } catch (error) {
      setOperationStatus('error');
      setOperationMessage('Failed to export session');
      console.error('Export failed:', error);
    }
  };

  const handleImport = async () => {
    if (!importFile) return;

    setOperationStatus('idle');
    const formData = new FormData();
    formData.append('file', importFile);

    try {
      const result = await importSession.mutateAsync(formData);
      setLastImportedProfileId(result.imported_profile_id);
      setOperationStatus('success');
      setOperationMessage(`Session imported. New profile ID: ${result.imported_profile_id}`);
      setImportDialogOpen(false);
      setImportFile(null);
    } catch (error) {
      setOperationStatus('error');
      setOperationMessage('Failed to import session');
      console.error('Import failed:', error);
    }
  };

  const handleRestore = async () => {
    if (!restoreProfileId || !restoreExportPath) return;

    setOperationStatus('idle');
    try {
      const result = await restoreSession.mutateAsync({
        profile_id: restoreProfileId,
        export_path: restoreExportPath,
      });
      setOperationStatus('success');
      setOperationMessage(result.message || 'Session restored successfully');
      setRestoreDialogOpen(false);
    } catch (error) {
      setOperationStatus('error');
      setOperationMessage('Failed to restore session');
      console.error('Restore failed:', error);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setImportFile(file);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Session Management</h1>
          <p className="text-muted-foreground">
            Export, import, and restore browser sessions with cookies and storage state
          </p>
        </div>
      </div>

      {/* Status Message */}
      {operationStatus !== 'idle' && (
        <Card className={operationStatus === 'success' ? 'border-green-500' : 'border-destructive'}>
          <CardContent className="py-4">
            <div className="flex items-center gap-3">
              {operationStatus === 'success' ? (
                <CheckCircle className="h-5 w-5 text-green-500" />
              ) : (
                <AlertCircle className="h-5 w-5 text-destructive" />
              )}
              <span>{operationMessage}</span>
              <Button
                variant="ghost"
                size="sm"
                className="ml-auto"
                onClick={() => setOperationStatus('idle')}
              >
                Dismiss
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Action Cards */}
      <div className="grid gap-6 md:grid-cols-3">
        {/* Export Card */}
        <Card className="hover:border-primary cursor-pointer" onClick={() => setExportDialogOpen(true)}>
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="p-3 bg-primary/10 rounded-lg">
                <Download className="h-6 w-6 text-primary" />
              </div>
              <div>
                <CardTitle>Export Session</CardTitle>
                <CardDescription>
                  Save profile session to file
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Export cookies, localStorage, and optionally the entire user data directory
              for backup or transfer to another machine.
            </p>
            <Button className="mt-4 w-full">
              <Download className="h-4 w-4 mr-2" />
              Export
            </Button>
          </CardContent>
        </Card>

        {/* Import Card */}
        <Card className="hover:border-primary cursor-pointer" onClick={() => setImportDialogOpen(true)}>
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="p-3 bg-green-500/10 rounded-lg">
                <Upload className="h-6 w-6 text-green-500" />
              </div>
              <div>
                <CardTitle>Import Session</CardTitle>
                <CardDescription>
                  Create profile from export
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Import a previously exported session file to create a new profile
              with all cookies and storage state restored.
            </p>
            <Button className="mt-4 w-full" variant="outline">
              <Upload className="h-4 w-4 mr-2" />
              Import
            </Button>
          </CardContent>
        </Card>

        {/* Restore Card */}
        <Card className="hover:border-primary cursor-pointer" onClick={() => setRestoreDialogOpen(true)}>
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="p-3 bg-orange-500/10 rounded-lg">
                <RotateCcw className="h-6 w-6 text-orange-500" />
              </div>
              <div>
                <CardTitle>Restore Session</CardTitle>
                <CardDescription>
                  Apply export to existing profile
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Restore a session export into an existing profile, overwriting
              its current cookies and storage state.
            </p>
            <Button className="mt-4 w-full" variant="outline">
              <RotateCcw className="h-4 w-4 mr-2" />
              Restore
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Recent Operations */}
      <Card>
        <CardHeader>
          <CardTitle>Session Information</CardTitle>
          <CardDescription>
            Understanding session exports and imports
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <div className="p-4 border rounded-lg">
              <h4 className="font-medium flex items-center gap-2">
                <FileArchive className="h-4 w-4" />
                What's Included in Export
              </h4>
              <ul className="mt-2 text-sm text-muted-foreground space-y-1">
                <li>- All cookies from the profile</li>
                <li>- localStorage and sessionStorage</li>
                <li>- IndexedDB data (when available)</li>
                <li>- Optional: Full user_data_dir (history, cache, etc.)</li>
              </ul>
            </div>
            <div className="p-4 border rounded-lg">
              <h4 className="font-medium flex items-center gap-2">
                <FolderOpen className="h-4 w-4" />
                Export Formats
              </h4>
              <ul className="mt-2 text-sm text-muted-foreground space-y-1">
                <li>- <strong>Standard:</strong> Playwright storage state JSON</li>
                <li>- <strong>Full:</strong> ZIP archive with user_data_dir</li>
                <li>- Compatible with session restore and import</li>
              </ul>
            </div>
          </div>

          {lastExportPath && (
            <div className="p-4 bg-muted rounded-lg">
              <h4 className="font-medium">Last Export</h4>
              <code className="text-sm break-all">{lastExportPath}</code>
            </div>
          )}

          {lastImportedProfileId && (
            <div className="p-4 bg-muted rounded-lg">
              <h4 className="font-medium">Last Imported Profile</h4>
              <code className="text-sm">{lastImportedProfileId}</code>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Export Dialog */}
      <Dialog open={exportDialogOpen} onOpenChange={setExportDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Export Session</DialogTitle>
            <DialogDescription>
              Export a profile's session data to a file
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="export-profile">Select Profile</Label>
              <Select value={selectedProfileId} onValueChange={setSelectedProfileId}>
                <SelectTrigger id="export-profile">
                  <SelectValue placeholder="Choose a profile" />
                </SelectTrigger>
                <SelectContent>
                  {profiles.map((profile) => (
                    <SelectItem key={profile.id} value={profile.id}>
                      {profile.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-center space-x-2">
              <Checkbox
                id="include-user-data"
                checked={includeUserDataDir}
                onCheckedChange={(checked) => setIncludeUserDataDir(checked as boolean)}
              />
              <Label htmlFor="include-user-data" className="text-sm">
                Include full user_data_dir (larger file, includes history and cache)
              </Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setExportDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleExport} disabled={!selectedProfileId || exportSession.isPending}>
              {exportSession.isPending ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Exporting...
                </>
              ) : (
                <>
                  <Download className="h-4 w-4 mr-2" />
                  Export
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Import Dialog */}
      <Dialog open={importDialogOpen} onOpenChange={setImportDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Import Session</DialogTitle>
            <DialogDescription>
              Import a session file to create a new profile
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label>Session File</Label>
              <div className="flex gap-2">
                <Input
                  type="text"
                  readOnly
                  value={importFile?.name || 'No file selected'}
                  className="flex-1"
                />
                <Button
                  variant="outline"
                  onClick={() => fileInputRef.current?.click()}
                >
                  Browse
                </Button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".json,.zip"
                  onChange={handleFileChange}
                  className="hidden"
                />
              </div>
              <p className="text-xs text-muted-foreground">
                Accepts .json (storage state) or .zip (full export) files
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setImportDialogOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleImport} disabled={!importFile || importSession.isPending}>
              {importSession.isPending ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Importing...
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4 mr-2" />
                  Import
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Restore Dialog */}
      <Dialog open={restoreDialogOpen} onOpenChange={setRestoreDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Restore Session</DialogTitle>
            <DialogDescription>
              Restore a session export into an existing profile
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="restore-profile">Target Profile</Label>
              <Select value={restoreProfileId} onValueChange={setRestoreProfileId}>
                <SelectTrigger id="restore-profile">
                  <SelectValue placeholder="Choose a profile" />
                </SelectTrigger>
                <SelectContent>
                  {profiles.map((profile) => (
                    <SelectItem key={profile.id} value={profile.id}>
                      {profile.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid gap-2">
              <Label htmlFor="export-path">Export File Path</Label>
              <Input
                id="export-path"
                value={restoreExportPath}
                onChange={(e) => setRestoreExportPath(e.target.value)}
                placeholder="C:\path\to\export.json"
              />
              <p className="text-xs text-muted-foreground">
                Enter the full path to the export file on this machine
              </p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setRestoreDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleRestore}
              disabled={!restoreProfileId || !restoreExportPath || restoreSession.isPending}
            >
              {restoreSession.isPending ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Restoring...
                </>
              ) : (
                <>
                  <RotateCcw className="h-4 w-4 mr-2" />
                  Restore
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
