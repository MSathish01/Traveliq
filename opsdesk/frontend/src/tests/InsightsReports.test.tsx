import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { InsightsView } from '../insights/InsightsView';
import { ReportsView } from '../reports/ReportsView';

describe('Phase 6: Insights & Reports Frontend Tests (OT16 / OT17)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe('InsightsView Component (OT16)', () => {
    it('fetches and displays weekly themes, delta, and sample tickets', async () => {
      const mockInsights = {
        themes: [
          {
            id: 'th-1',
            name: 'refund delay',
            count_this_week: 12,
            count_last_week: 8,
            percent_change: 50.0,
            distinct_agencies_affected: 3,
            product_or_bug_link: 'https://jira.example.test/browse/PAY-101',
            sample_tickets: [
              {
                id: 'tick-1',
                ref: 'OPS-261100-REF1',
                title: 'Refund delayed 14 days',
                tboh: 'TBOH-300412',
                priority: 'urgent',
                status: 'open',
                created_at: '2026-11-17T08:00:00',
              },
            ],
          },
          {
            id: 'th-2',
            name: 'inventory sync',
            count_this_week: 6,
            count_last_week: 6,
            percent_change: 0.0,
            distinct_agencies_affected: 2,
            product_or_bug_link: null,
            sample_tickets: [],
          },
        ],
        total_tickets_this_week: 18,
        total_tickets_last_week: 14,
        window_start: '2026-11-10T00:00:00',
        window_end: '2026-11-17T00:00:00',
      };

      global.fetch = vi.fn().mockImplementation((url: string) => {
        if (url.includes('/api/v1/insights/themes')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockInsights),
          });
        }
        return Promise.reject(new Error('Unknown url'));
      });

      render(<InsightsView token="mock-token" />);

      await waitFor(() => {
        expect(screen.getByText('refund delay')).toBeDefined();
        expect(screen.getByText('+50%')).toBeDefined();
        expect(screen.getByText(/3 agencies affected/i)).toBeDefined();
        expect(screen.getByText('inventory sync')).toBeDefined();
      });

      // Expand sample tickets
      const sampleBtn = screen.getByText(/1 sample ticket/i);
      fireEvent.click(sampleBtn);

      await waitFor(() => {
        expect(screen.getByText('OPS-261100-REF1')).toBeDefined();
        expect(screen.getByText('Refund delayed 14 days')).toBeDefined();
      });
    });
  });

  describe('ReportsView Component (OT17)', () => {
    it('fetches exact matching count, initiates streaming CSV download, and searches archive', async () => {
      // Mock window.URL.createObjectURL and revokeObjectURL
      window.URL.createObjectURL = vi.fn().mockReturnValue('blob:mock-url');
      window.URL.revokeObjectURL = vi.fn();

      const mockArchived = {
        items: [
          {
            archive_id: 'arch-1',
            ticket_id: 't-old-1',
            ref: 'OPS-OLD-999',
            tboh: 'TBOH-100200',
            archived_at: '2026-11-17T05:00:00',
            payload: {
              ticket: {
                id: 't-old-1',
                ref: 'OPS-OLD-999',
                tboh: 'TBOH-100200',
                title: 'Old closed booking',
                priority: 'low',
                status: 'closed',
                region: 'Europe',
              },
            },
          },
        ],
        count: 1,
      };

      global.fetch = vi.fn().mockImplementation((url: string) => {
        if (url.includes('/api/v1/data/export/count')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ count: 42 }),
          });
        }
        if (url.includes('/api/v1/data/export?')) {
          return Promise.resolve({
            ok: true,
            blob: () => Promise.resolve(new Blob(['ref,tboh\nOPS-1,TBOH-123456'])),
          });
        }
        if (url.includes('/api/v1/data/archive/search')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockArchived),
          });
        }
        return Promise.reject(new Error('Unknown url'));
      });

      render(<ReportsView token="mock-token" userRole="lead" />);

      await waitFor(() => {
        expect(screen.getByText('42')).toBeDefined();
      });

      // Click export button
      const exportBtn = screen.getByRole('button', { name: /Export 42 Tickets \(CSV\)/i });
      fireEvent.click(exportBtn);

      await waitFor(() => {
        expect(screen.getByText(/Successfully exported 42 matching tickets/i)).toBeDefined();
      });

      // Search archive
      const searchInput = screen.getByPlaceholderText(/e\.g\. TBOH-300412/i);
      fireEvent.change(searchInput, { target: { value: 'TBOH-100200' } });

      const searchBtn = screen.getByRole('button', { name: 'Search' });
      fireEvent.click(searchBtn);

      await waitFor(() => {
        expect(screen.getByText('OPS-OLD-999')).toBeDefined();
        expect(screen.getByText('Old closed booking')).toBeDefined();
      });
    });
  });
});
