import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { SlaBadge } from '../sla/SlaBadge';
import { SimulationClockWidget } from '../sla/SimulationClockWidget';
import { EscalateTicketDialog } from '../sla/EscalateTicketDialog';

describe('Phase 5: Travel-Aware SLA & Escalation Frontend Tests', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe('SlaBadge Component (OT12/OT13)', () => {
    it('renders on_track badge with normal state', () => {
      render(<SlaBadge state="on_track" timeRemainingMinutes={360} showDetails />);
      expect(screen.getByTestId('sla-badge-on-track')).toBeDefined();
      expect(screen.getByText('SLA On Track')).toBeDefined();
      expect(screen.getByText('(6h 0m left)')).toBeDefined();
    });

    it('renders at_risk badge with bouncing alert when >= 75%', () => {
      render(<SlaBadge state="at_risk" timeRemainingMinutes={45} showDetails />);
      expect(screen.getByTestId('sla-badge-at-risk')).toBeDefined();
      expect(screen.getByText(/AT RISK/i)).toBeDefined();
      expect(screen.getByText('(45m left)')).toBeDefined();
    });

    it('renders breached badge with pulsing alert when >= 100%', () => {
      render(<SlaBadge state="breached" timeRemainingMinutes={0} />);
      expect(screen.getByTestId('sla-badge-breached')).toBeDefined();
      expect(screen.getByText('SLA BREACHED')).toBeDefined();
    });
  });

  describe('SimulationClockWidget Component (OT13)', () => {
    it('fetches and displays the simulation clock, allows advancing time', async () => {
      const mockClock = {
        current_simulated_time: '2026-11-17T12:00:00',
        offset_minutes: 0,
      };

      global.fetch = vi.fn().mockImplementation((url: string, _opts?: any) => {
        if (url.includes('/api/v1/sla/clock/advance')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                current_simulated_time: '2026-11-17T13:00:00',
                offset_minutes: 60,
              }),
          });
        }
        if (url.includes('/api/v1/sla/clock')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockClock),
          });
        }
        return Promise.reject(new Error('Unknown url'));
      });

      const onAdvanced = vi.fn();
      render(<SimulationClockWidget token="mock-token" onClockAdvanced={onAdvanced} />);

      await waitFor(() => {
        expect(screen.getByTestId('simulation-clock-widget')).toBeDefined();
        expect(screen.getByText(/Trip Clock/i)).toBeDefined();
      });

      const advanceBtn = screen.getByTestId('clock-advance-1h');
      fireEvent.click(advanceBtn);

      await waitFor(() => {
        expect(onAdvanced).toHaveBeenCalled();
      });
    });
  });

  describe('EscalateTicketDialog Component (OT14)', () => {
    it('submits escalation request with selected reason and note', async () => {
      global.fetch = vi.fn().mockImplementation((url: string, _opts?: any) => {
        if (url.includes('/api/v1/tickets/ticket-123/escalate')) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                id: 'esc-1',
                ticket_id: 'ticket-123',
                reason_code: 'CHECKIN_IMMINENT',
                note: 'Guest stranded at airport counter.',
              }),
          });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve([]) });
      });

      const onEscalated = vi.fn();
      const onClose = vi.fn();

      render(
        <EscalateTicketDialog
          ticketId="ticket-123"
          ticketRef="TKT-123"
          token="mock-token"
          onClose={onClose}
          onEscalated={onEscalated}
        />
      );

      // Verify dialog renders
      expect(screen.getByTestId('escalate-ticket-dialog')).toBeDefined();

      const textarea = screen.getByTestId('escalation-note-input');
      fireEvent.change(textarea, { target: { value: 'Guest stranded at airport counter.' } });

      const submitBtn = screen.getByTestId('confirm-escalation-button');
      fireEvent.click(submitBtn);

      await waitFor(() => {
        expect(onEscalated).toHaveBeenCalled();
        expect(onClose).toHaveBeenCalled();
      });
    });
  });
});
