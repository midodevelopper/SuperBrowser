import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Home,
  Users,
  Tag,
  Settings,
  Cloud,
  ChevronLeft,
  ChevronRight,
  Monitor,
  Globe,
  Cookie,
  Shield,
  Zap,
  Puzzle,
  Server,
  Lock,
  Cpu,
  FileText,
  Archive,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

const navItems = [
  { path: '/', icon: Home, label: 'Dashboard' },
  { path: '/profiles', icon: Users, label: 'Profiles' },
  { path: '/proxies', icon: Globe, label: 'Proxies' },
  { path: '/cookies', icon: Cookie, label: 'Cookies' },
  { path: '/tags', icon: Tag, label: 'Tags' },
  { path: '/anti-detection', icon: Shield, label: 'Anti-Detection' },
  { path: '/advanced-features', icon: Zap, label: 'Advanced Features' },
  { path: '/extensions', icon: Puzzle, label: 'Extensions' },
  { path: '/dns', icon: Server, label: 'DNS Resolvers' },
  { path: '/tls', icon: Lock, label: 'TLS Profiles' },
  { path: '/native', icon: Cpu, label: 'Native Services' },
  { path: '/logs', icon: FileText, label: 'Logs & Audit' },
  { path: '/sessions', icon: Archive, label: 'Sessions' },
  { path: '/settings', icon: Settings, label: 'Settings' },
  { path: '/sync', icon: Cloud, label: 'Sync' },
];

interface SidebarProps {
  collapsed?: boolean;
  onCollapsedChange?: (collapsed: boolean) => void;
}

export function Sidebar({ collapsed: controlledCollapsed, onCollapsedChange }: SidebarProps) {
  const [uncontrolledCollapsed, setUncontrolledCollapsed] = useState(false);
  const isControlled = controlledCollapsed !== undefined;
  const collapsed = isControlled ? controlledCollapsed : uncontrolledCollapsed;
  const setCollapsed = isControlled ? onCollapsedChange! : setUncontrolledCollapsed;

  return (
    <TooltipProvider>
      <aside
        className={cn(
          'flex h-screen flex-col border-r bg-card transition-all duration-300',
          collapsed ? 'w-16' : 'w-60'
        )}
      >
        {/* Logo */}
        <div className="flex h-14 items-center border-b px-4">
          <Monitor className="h-6 w-6 text-primary" />
          {!collapsed && (
            <span className="ml-2 text-lg font-semibold">Super Browser</span>
          )}
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 p-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            return collapsed ? (
              <Tooltip key={item.path}>
                <TooltipTrigger asChild>
                  <NavLink
                    to={item.path}
                    className={({ isActive }) =>
                      cn(
                        'flex h-10 w-10 items-center justify-center rounded-md transition-colors',
                        isActive
                          ? 'bg-primary text-primary-foreground'
                          : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
                      )
                    }
                  >
                    <Icon className="h-5 w-5" />
                  </NavLink>
                </TooltipTrigger>
                <TooltipContent side="right">
                  {item.label}
                </TooltipContent>
              </Tooltip>
            ) : (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  cn(
                    'flex h-10 items-center gap-3 rounded-md px-3 transition-colors',
                    isActive
                      ? 'bg-primary text-primary-foreground'
                      : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
                  )
                }
              >
                <Icon className="h-5 w-5" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        {/* Collapse Button */}
        <div className="border-t p-2">
          <Button
            variant="ghost"
            size="icon"
            className="w-full"
            onClick={() => setCollapsed(!collapsed)}
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </Button>
        </div>
      </aside>
    </TooltipProvider>
  );
}
