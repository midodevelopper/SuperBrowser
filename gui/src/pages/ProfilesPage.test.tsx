import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter } from 'react-router-dom';
import { ProfilesPage } from './ProfilesPage';

// Mock the API hooks
vi.mock('@/lib/api', () => ({
  useProfiles: vi.fn(() => ({
    data: {
      items: [
        {
          id: '1',
          name: 'Test Profile 1',
          group_name: 'Group A',
          tags: ['test', 'demo'],
          status: 'stopped',
          config: {},
          engine_type: 'playwright',
          user_data_dir: '/path/to/data',
          created_at: Date.now() / 1000,
          updated_at: Date.now() / 1000,
        },
        {
          id: '2',
          name: 'Test Profile 2',
          group_name: null,
          tags: [],
          status: 'stopped',
          config: {},
          engine_type: 'playwright',
          user_data_dir: '/path/to/data2',
          created_at: Date.now() / 1000,
          updated_at: Date.now() / 1000,
        },
      ],
      total: 2,
      limit: 100,
      offset: 0,
      has_more: false,
    },
    isLoading: false,
    refetch: vi.fn(),
  })),
  useCreateProfile: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useDeleteProfile: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useStartProfile: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useStopProfile: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useCloneProfile: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useBulkDeleteProfiles: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useBulkStartProfiles: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useBulkStopProfiles: vi.fn(() => ({
    mutate: vi.fn(),
    mutateAsync: vi.fn(),
    isPending: false,
  })),
  useGroups: vi.fn(() => ({
    data: ['Group A', 'Group B'],
    isLoading: false,
  })),
}));

describe('ProfilesPage', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    });
  });

  const renderPage = () => {
    return render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <ProfilesPage />
        </BrowserRouter>
      </QueryClientProvider>
    );
  };

  it('renders the Create Profile button', () => {
    renderPage();
    expect(screen.getByText('Create Profile')).toBeInTheDocument();
  });

  it('renders profiles in the table', () => {
    renderPage();
    expect(screen.getByText('Test Profile 1')).toBeInTheDocument();
    expect(screen.getByText('Test Profile 2')).toBeInTheDocument();
  });

  it('renders group badge for profiles with groups', () => {
    renderPage();
    expect(screen.getByText('Group A')).toBeInTheDocument();
  });

  it('renders tag badges for profiles with tags', () => {
    renderPage();
    expect(screen.getByText('test')).toBeInTheDocument();
    expect(screen.getByText('demo')).toBeInTheDocument();
  });

  it('renders profile count', () => {
    renderPage();
    expect(screen.getByText(/Showing 2 of 2 profiles/)).toBeInTheDocument();
  });

  it('renders search input', () => {
    renderPage();
    expect(screen.getByPlaceholderText('Search profiles...')).toBeInTheDocument();
  });

  it('filters profiles by search query', async () => {
    renderPage();
    const searchInput = screen.getByPlaceholderText('Search profiles...');

    fireEvent.change(searchInput, { target: { value: 'Test Profile 1' } });

    await waitFor(() => {
      expect(screen.getByText('Test Profile 1')).toBeInTheDocument();
    });
  });

  it('opens create dialog when clicking Create Profile button', async () => {
    renderPage();
    const createButton = screen.getByText('Create Profile');

    fireEvent.click(createButton);

    await waitFor(() => {
      expect(screen.getByText('Create New Profile')).toBeInTheDocument();
    });
  });
});
