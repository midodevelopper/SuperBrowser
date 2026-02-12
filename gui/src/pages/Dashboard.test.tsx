import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@/test/test-utils';
import Dashboard from './Dashboard';

// Mock the API module
vi.mock('@/lib/api', async () => {
  const actual = await vi.importActual('@/lib/api');
  return {
    ...actual,
    useHealth: vi.fn(() => ({
      data: { status: 'ok', version: '2.0.0', uptime_seconds: 3600 },
      isLoading: false,
      error: null,
    })),
    useProfileStats: vi.fn(() => ({
      data: { total: 10, running: 3, stopped: 7, groups: 2 },
      isLoading: false,
    })),
  };
});

describe('Dashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders dashboard content', () => {
    render(<Dashboard />);

    // Dashboard shows System Status section
    expect(screen.getByText('System Status')).toBeInTheDocument();
    expect(screen.getByText('Engine Status')).toBeInTheDocument();
  });

  it('displays profile stats', async () => {
    render(<Dashboard />);

    await waitFor(() => {
      expect(screen.getByText('Total Profiles')).toBeInTheDocument();
      expect(screen.getByText('10')).toBeInTheDocument();
    });
  });

  it('displays running profile count', async () => {
    render(<Dashboard />);

    await waitFor(() => {
      expect(screen.getByText('Running')).toBeInTheDocument();
      expect(screen.getByText('3')).toBeInTheDocument();
    });
  });

  it('displays connection status', async () => {
    render(<Dashboard />);

    await waitFor(() => {
      expect(screen.getByText(/Connected to engine v2.0.0/)).toBeInTheDocument();
    });
  });
});
