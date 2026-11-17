import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { AuditView } from '../admin/AuditView';
import { ConfigView } from '../admin/ConfigView';
import { UsersAdminView } from '../admin/UsersAdminView';
import { ForbiddenView, NotFoundView, ServerErrorView } from '../system/SystemViews';

describe('Phase 7: Roles Hardening, Admin & System Views Frontend Tests', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe('AuditView Component (OT21 - Append-Only Audit Trail)', () => {
    it('fetches and renders audit log entries with expandable metadata inspector', async () => {
      const mockEvents = [
        {
          id: 'evt-001',
          actor_id: 'usr-lead-01',
          actor_name: 'David Vance (Lead)',
          action: 'ticket.escalated',
          object_type: 'ticket',
          object_id: 'tkt-12345',
          metadata: { reason: 'Approaching SLA deadline', target_tier: 'T2_SUPPORT' },
          created_at: '2026-11-17T10:30:00Z',
        },
        {
          id: 'evt-002',
          actor_id: 'usr-agent-02',
          actor_name: 'Priya Sharma (Agent)',
          action: 'ticket.status_change',
          object_type: 'ticket',
          object_id: 'tkt-67890',
          metadata: { old_status: 'triage', new_status: 'assigned' },
          created_at: '2026-11-17T11:00:00Z',
        },
      ];

      global.fetch = vi.fn().mockImplementation((url: string) => {
        if (url.includes('/api/v1/audit')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ total: 2, items: mockEvents }),
          });
        }
        return Promise.reject(new Error('Unknown url'));
      });

      render(<AuditView token="mock-token" />);

      // Wait for table to load
      await waitFor(() => {
        expect(screen.getByText('ticket.escalated')).toBeDefined();
        expect(screen.getByText('David Vance (Lead)')).toBeDefined();
        expect(screen.getByText('ticket.status_change')).toBeDefined();
        expect(screen.getByText('Priya Sharma (Agent)')).toBeDefined();
      });

      // Expand first event's JSON metadata using data-testid
      const inspectBtn = screen.getByTestId('audit-toggle-evt-001');
      fireEvent.click(inspectBtn);

      await waitFor(() => {
        expect(screen.getByText(/Approaching SLA deadline/i)).toBeDefined();
        expect(screen.getByText(/T2_SUPPORT/i)).toBeDefined();
      });
    });

    it('displays access restriction error message on 403 Forbidden', async () => {
      global.fetch = vi.fn().mockImplementation(() =>
        Promise.resolve({
          ok: false,
          status: 403,
          json: () => Promise.resolve({ detail: 'Forbidden' }),
        })
      );

      render(<AuditView token="requester-token" />);

      await waitFor(() => {
        expect(
          screen.getByText(/Access denied: Audit log is restricted to Lead and Admin roles/i)
        ).toBeDefined();
      });
    });
  });

  describe('ConfigView Component (Dynamic Rules & SLA Config)', () => {
    it('loads active config version and allows saving new routing and SLA parameters', async () => {
      const mockConfig = {
        config: {
          routing_weights: { region: 40, availability: 25, capacity: 20, skill: 15 },
          sla_base_hours: { urgent: 4, high: 8, normal: 24, low: 48 },
          retention_days: 90,
        },
        version: 3,
        created_at: '2026-11-17T08:00:00Z',
      };

      const mockHistory = [
        {
          version: 2,
          config: mockConfig.config,
          created_at: '2026-11-16T10:00:00Z',
          is_active: false,
        },
      ];

      global.fetch = vi.fn().mockImplementation((url: string, opts?: any) => {
        if (url.includes('/api/v1/config/history')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ history: mockHistory }),
          });
        }
        if (url.includes('/api/v1/config') && opts?.method === 'POST') {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                status: 'success',
                message: 'Configuration updated successfully! New active revision: v4',
                version: 4,
              }),
          });
        }
        if (url.includes('/api/v1/config')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockConfig),
          });
        }
        return Promise.reject(new Error('Unknown url'));
      });

      render(<ConfigView token="lead-token" />);

      await waitFor(() => {
        expect(screen.getByText(/ACTIVE VERSION/i)).toBeDefined();
        expect(screen.getByText(/Total: 100 pts/i)).toBeDefined();
      });

      // Click Save Configuration
      const saveBtn = screen.getByTestId('save-config-btn');
      fireEvent.click(saveBtn);

      await waitFor(() => {
        expect(
          screen.getByText(/Configuration updated successfully! New active revision: v4/i)
        ).toBeDefined();
      });
    });
  });

  describe('UsersAdminView Component (Role Directory & Demo Personas)', () => {
    it('renders user directory with roles and demo accounts switcher card', async () => {
      const mockUsers = [
        {
          id: 'u1',
          name: 'Sarah Connor',
          email: 'sarah@agency.com',
          role: 'requester',
          agency_id: 'ag-1',
          agency_name: 'Skyline Travel',
          regions: ['North America'],
          skills: [],
          availability: 'online',
          capacity: 5,
          active: true,
        },
        {
          id: 'u2',
          name: 'Alex Rivera',
          email: 'alex@opsdesk.internal',
          role: 'agent',
          agency_id: null,
          agency_name: null,
          regions: ['Europe', 'North America'],
          skills: ['VIP', 'Refunds'],
          availability: 'online',
          capacity: 3,
          active: true,
        },
      ];

      const mockDemoAccounts = {
        requesters: [{ id: 'd-req-1', email: 'sarah@agency.com', name: 'Sarah Connor', role: 'requester', agency_name: 'Skyline Travel' }],
        agents: [{ id: 'd-ag-1', email: 'alex@opsdesk.internal', name: 'Alex Rivera', role: 'agent', skills: ['VIP', 'Refunds'] }],
        escalation_managers: [{ id: 'd-esc-1', email: 'escalation@opsdesk.internal', name: 'Dana Scully', role: 'escalation_manager' }],
        leads: [{ id: 'd-lead-1', email: 'lead@opsdesk.internal', name: 'David Vance', role: 'lead' }],
        admins: [{ id: 'd-adm-1', email: 'admin@opsdesk.internal', name: 'System Admin', role: 'admin' }],
      };

      global.fetch = vi.fn().mockImplementation((url: string) => {
        if (url.includes('/api/v1/admin/users')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockUsers),
          });
        }
        if (url.includes('/api/v1/auth/demo-accounts')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ accounts: mockDemoAccounts }),
          });
        }
        return Promise.reject(new Error('Unknown url'));
      });

      render(<UsersAdminView token="admin-token" />);

      await waitFor(() => {
        expect(screen.getAllByText('Sarah Connor').length).toBeGreaterThan(0);
        expect(screen.getAllByText('Alex Rivera').length).toBeGreaterThan(0);
        expect(screen.getByText(/Evaluator Persona Switcher/i)).toBeDefined();
        expect(screen.getByTitle('Copy lead@opsdesk.internal')).toBeDefined();
      });
    });
  });

  describe('SystemViews Component (403 Forbidden, 404 Not Found, 500 Crash)', () => {
    it('renders ForbiddenView and fires onBack callback', () => {
      const handleBack = vi.fn();
      render(
        <ForbiddenView
          onBack={handleBack}
          message="Requesters are not permitted to access operational queues."
        />
      );

      expect(screen.getByTestId('forbidden-view')).toBeDefined();
      expect(screen.getByText('403: Access Restricted')).toBeDefined();
      expect(
        screen.getByText('Requesters are not permitted to access operational queues.')
      ).toBeDefined();

      const backBtn = screen.getByRole('button', { name: /Return to Allowed Dashboard/i });
      fireEvent.click(backBtn);
      expect(handleBack).toHaveBeenCalledTimes(1);
    });

    it('renders NotFoundView and fires onBack callback', () => {
      const handleBack = vi.fn();
      render(<NotFoundView onBack={handleBack} message="Ticket T-999 not found" />);

      expect(screen.getByTestId('not-found-view')).toBeDefined();
      expect(screen.getByText('404: Resource Not Found')).toBeDefined();
      expect(screen.getByText('Ticket T-999 not found')).toBeDefined();

      const backBtn = screen.getByRole('button', { name: /Back to Safety/i });
      fireEvent.click(backBtn);
      expect(handleBack).toHaveBeenCalledTimes(1);
    });

    it('renders ServerErrorView with correlation ID and fires onBack callback', () => {
      const handleBack = vi.fn();
      render(
        <ServerErrorView
          onBack={handleBack}
          message="Database connection reset"
          correlationId="REQ-CORR-778899"
        />
      );

      expect(screen.getByTestId('server-error-view')).toBeDefined();
      expect(screen.getByText('500: Server Exception')).toBeDefined();
      expect(screen.getByText(/REQ-CORR-778899/i)).toBeDefined();

      const backBtn = screen.getByRole('button', { name: /Reload Application/i });
      fireEvent.click(backBtn);
      expect(handleBack).toHaveBeenCalledTimes(1);
    });
  });
});
