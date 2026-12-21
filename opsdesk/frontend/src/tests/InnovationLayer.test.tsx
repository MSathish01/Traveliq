import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { TripClockUrgencyCard } from '../tickets/TripClockUrgencyCard';
import { IntakeReviewView } from '../intake/IntakeReviewView';
import { CaseMemoryCard } from '../tickets/CaseMemoryCard';

describe('Phase 8: Innovation Layer Frontend Tests (OT15, OT22, OT23, OT28)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe('TripClockUrgencyCard & Save Window (OT15)', () => {
    it('renders urgency score and toggles breakdown details', () => {
      render(
        <TripClockUrgencyCard
          urgencyScore={85}
          urgencyBreakdown={{
            priority_pts: 35,
            trip_clock_pts: 25,
            sla_share_pts: 15,
            agency_tier_pts: 10,
            hours_to_checkin: 6.5,
          }}
        />
      );

      expect(screen.getByText('85 / 100')).toBeDefined();
      expect(screen.getByText(/Trip-Clock Urgency/i)).toBeDefined();

      // Click toggle breakdown
      const toggleBtn = screen.getByLabelText('Toggle breakdown');
      fireEvent.click(toggleBtn);

      expect(screen.getByText(/Priority Weight/i)).toBeDefined();
      expect(screen.getByText('35 pts')).toBeDefined();
      expect(screen.getByText(/6.5h to check-in/i)).toBeDefined();
      expect(screen.getByText('10 pts')).toBeDefined();
    });

    it('renders Save Window breach alert with 1-click escalate button when active (OT15)', () => {
      const handleEscalate = vi.fn();
      render(
        <TripClockUrgencyCard
          urgencyScore={90}
          saveWindowActive={true}
          saveWindowBreachMinutes={45}
          onEscalateClick={handleEscalate}
        />
      );

      expect(screen.getByText(/Save Window Active \(OT15 Alert\)/i)).toBeDefined();
      expect(screen.getByText(/Queue backlog handling time exceeds remaining SLA buffer/i)).toBeDefined();
      expect(screen.getByText(/45 minutes/i)).toBeDefined();

      const escalateBtn = screen.getByText('1-Click Escalate');
      fireEvent.click(escalateBtn);
      expect(handleEscalate).toHaveBeenCalledTimes(1);
    });
  });

  describe('IntakeReviewView Component (OT22 / OT23 / Cost View)', () => {
    const mockItems = [
      {
        id: 'ticket-held-1',
        ref: 'OPS-FLOOD-01',
        title: 'Spam burst flood copy',
        description: 'Repeated burst test',
        tboh: 'TBOH-999001',
        agency_id: 'agency-1',
        intake_score: 85,
        intake_color: 'red',
        intake_status: 'held',
        intake_reasons: ['FLOOD_SURPLUS: Burst of 5+ tickets', 'HIGH_FREQUENCY (+20)'],
        created_at: '2026-11-17T12:00:00Z',
      },
      {
        id: 'ticket-yellow-2',
        ref: 'OPS-REP-02',
        title: 'Repeated agency inquiry',
        description: 'Normal repeated inquiry',
        tboh: 'TBOH-999002',
        agency_id: 'agency-1',
        intake_score: 40,
        intake_color: 'yellow',
        intake_status: 'flagged',
        intake_reasons: ['HIGH_FREQUENCY (+20)', 'DUPLICATE_REPEAT (+20)'],
        created_at: '2026-11-17T12:05:00Z',
      },
    ];

    const mockCost = {
      measured_cost_per_ticket_usd: 0.0034,
      commercial_tool_cost_per_agent_month_usd: 165.0,
      total_tickets_processed: 1250,
      total_hosting_cost_usd: 4.25,
      comparative_commercial_cost_usd: 1650.0,
      estimated_monthly_savings_usd: 1645.75,
      savings_percentage: 99.7,
      methodology: 'AWS ECS Fargate c6g.medium + Aurora Serverless v2',
    };

    beforeEach(() => {
      global.fetch = vi.fn().mockImplementation((url: string) => {
        if (url.includes('/api/v1/intake/items')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockItems),
          });
        }
        if (url.includes('/api/v1/config/cost-analysis')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockCost),
          });
        }
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ status: 'ok' }),
        });
      });
    });

    it('loads and displays held and flagged tickets with deterministic scores', async () => {
      render(<IntakeReviewView token="test-token" />);

      await waitFor(() => {
        expect(screen.getByText('Smart Intake Gate & Review Desk')).toBeDefined();
        expect(screen.getByText('OPS-FLOOD-01')).toBeDefined();
        expect(screen.getByText('85/100 RED')).toBeDefined();
        expect(screen.getByText('40/100 YELLOW')).toBeDefined();
      });
    });

    it('opens cost and efficiency analysis modal showing measured $0.0034/ticket', async () => {
      render(<IntakeReviewView token="test-token" />);

      await waitFor(() => {
        expect(screen.getByText(/Cost & Efficiency Analysis/i)).toBeDefined();
      });

      const costBtn = screen.getByText(/Cost & Efficiency Analysis/i);
      fireEvent.click(costBtn);

      await waitFor(() => {
        expect(screen.getByText('Hosting Cost vs Commercial Pricing')).toBeDefined();
        expect(screen.getByText('$0.0034')).toBeDefined();
        expect(screen.getByText('$165')).toBeDefined();
        expect(screen.getByText(/99.7% savings/i)).toBeDefined();
      });
    });
  });

  describe('CaseMemoryCard Component (OT28: Story So Far & Memory)', () => {
    const mockStory = {
      ticket_ref: 'OPS-1001',
      narrative: 'Ticket was created with intent refund. Transferred to Sarah Agent. Currently open.',
      total_transfers: 1,
      distinct_intents: ['refund'],
      milestones: [
        {
          timestamp: '2026-11-17T10:00:00Z',
          type: 'ticket.created',
          summary: 'Ticket created with priority normal',
          actor: 'System',
        },
      ],
    };

    const mockMemory = {
      ticket_ref: 'OPS-1001',
      agency_id: 'agency-1',
      matches: [
        {
          ticket_id: 'ticket-99',
          ref: 'OPS-PRIOR-99',
          title: 'Passenger requested refund on cancelled flight',
          similarity_score: 0.85,
          similarity_pct: 85,
          reason: 'Token overlap (85%) and matching refund intent cluster',
          status: 'resolved',
          created_at: '2026-11-16T10:00:00Z',
        },
      ],
    };

    beforeEach(() => {
      global.fetch = vi.fn().mockImplementation((url: string) => {
        if (url.includes('/story')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockStory),
          });
        }
        if (url.includes('/case-memory')) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve(mockMemory),
          });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      });
    });

    it('renders factual narrative and milestones strictly from DB facts', async () => {
      render(<CaseMemoryCard ticketId="t-1" token="test-token" />);

      await waitFor(() => {
        expect(screen.getByText(/Factual Case Summary/i)).toBeDefined();
        expect(screen.getByText(/Ticket was created with intent refund/i)).toBeDefined();
        expect(screen.getByText(/Ticket created with priority normal/i)).toBeDefined();
      });
    });

    it('switches to Case Memory tab and displays reworded matches with similarity % (OT28)', async () => {
      render(<CaseMemoryCard ticketId="t-1" token="test-token" />);

      await waitFor(() => {
        expect(screen.getByText(/Case Memory \(1\)/i)).toBeDefined();
      });

      const memoryTab = screen.getByText(/Case Memory \(1\)/i);
      fireEvent.click(memoryTab);

      await waitFor(() => {
        expect(screen.getByText('OPS-PRIOR-99')).toBeDefined();
        expect(screen.getByText('85% Match')).toBeDefined();
        expect(screen.getByText(/Token overlap \(85%\)/i)).toBeDefined();
      });
    });
  });
});
