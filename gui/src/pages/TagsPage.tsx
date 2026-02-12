import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Tag, Search, Users } from 'lucide-react';
import { useTagsWithCount } from '@/lib/api';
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

export function TagsPage() {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const { data: tagsWithCount, isLoading } = useTagsWithCount();

  // Filter tags by search
  const filteredTags = tagsWithCount?.filter((item) =>
    item.tag.toLowerCase().includes(searchQuery.toLowerCase())
  ) || [];

  const handleTagClick = (tag: string) => {
    // Navigate to profiles page with tag filter
    navigate(`/profiles?tag=${encodeURIComponent(tag)}`);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <p className="text-muted-foreground">
            Manage and organize your profile tags
          </p>
        </div>
      </div>

      {/* Search */}
      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search tags..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="pl-8"
        />
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Tags</CardTitle>
            <Tag className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{tagsWithCount?.length || 0}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Most Used</CardTitle>
            <Tag className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {tagsWithCount?.[0]?.tag || '-'}
            </div>
            <p className="text-xs text-muted-foreground">
              {tagsWithCount?.[0]?.count || 0} profiles
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Tagged Profiles</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {tagsWithCount?.reduce((sum, item) => sum + item.count, 0) || 0}
            </div>
            <p className="text-xs text-muted-foreground">
              Total tag assignments
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Tags Table */}
      <Card>
        <CardHeader>
          <CardTitle>All Tags</CardTitle>
          <CardDescription>
            Click on a tag to view all profiles with that tag
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Tag</TableHead>
                <TableHead className="text-right">Profiles</TableHead>
                <TableHead className="w-24"></TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {isLoading ? (
                <TableRow>
                  <TableCell colSpan={3} className="text-center py-8">
                    Loading tags...
                  </TableCell>
                </TableRow>
              ) : filteredTags.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={3} className="text-center py-8">
                    {searchQuery ? 'No tags found matching your search.' : 'No tags found. Create profiles with tags to see them here.'}
                  </TableCell>
                </TableRow>
              ) : (
                filteredTags.map((item) => (
                  <TableRow key={item.tag}>
                    <TableCell>
                      <button
                        className="flex items-center gap-2 hover:underline"
                        onClick={() => handleTagClick(item.tag)}
                      >
                        <Badge variant="secondary">{item.tag}</Badge>
                      </button>
                    </TableCell>
                    <TableCell className="text-right">
                      <span className="text-muted-foreground">{item.count}</span>
                    </TableCell>
                    <TableCell>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleTagClick(item.tag)}
                      >
                        View
                      </Button>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Tag Cloud */}
      {filteredTags.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Tag Cloud</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {filteredTags.map((item) => (
                <Badge
                  key={item.tag}
                  variant="outline"
                  className="cursor-pointer hover:bg-accent"
                  style={{
                    fontSize: `${Math.min(1.5, 0.75 + item.count * 0.1)}rem`,
                  }}
                  onClick={() => handleTagClick(item.tag)}
                >
                  {item.tag} ({item.count})
                </Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
