import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { TicketList } from '../tickets/TicketList';
import { TicketDetailView } from '../tickets/TicketDetailView';

describe('TicketList Component', () => {
  it('renders search and filter controls and empty state when no tickets', async () => {
    // Mock fetch for /api/v1/tickets
    vi.spyOn(window, 'fetch').mockImplementationOnce(() =>
      Promise.resolve({
        ok: true,
        json: () => Promise.resolve([]),
      } as Response)
    );

    render(
      <TicketList
        token="test-token"
        onSelectTicket={vi.fn()}
        onNewTicketClick={vi.fn()}
      />
    );

    expect(await screen.findByText('No tickets found')).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Search ref, title, TBOH/i)).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /new ticket/i }).length).toBeGreaterThanOrEqual(1);
  });
});

describe('TicketDetailView Component', () => {
  it('renders ticket details, timeline, and linked cases', async () => {
    const mockTicket = {
      id: 'ticket-123',
      ref: 'OPS-100245',
      agency_id: 'agency-1',
      requester_id: 'user-1',
      owner_id: null,
      tboh: 'TBOH-100245',
      title: 'Refund requested for cancelled flight',
      description: 'Customer needs refund for cancelled flight.',
      priority: 'high',
      intent: 'refund',
      intent_source: 'manual',
      status: 'open',
      check_in_at: '2026-12-01T10:00:00Z',
      lcd_at: '2026-11-28T10:00:00Z',
      region: 'South-East Asia',
      created_at: '2026-11-16T12:00:00Z',
      updated_at: '2026-11-16T12:00:00Z',
      closed_at: null,
    };

    const mockTimeline = [
      {
        id: 'tl-1',
        ticket_id: 'ticket-123',
        actor_id: 'user-1',
        type: 'ticket.created',
        summary: 'Ticket OPS-100245 created by user',
        metadata: {},
        created_at: '2026-11-16T12:00:00Z',
      },
    ];

    const mockLinks = [
      {
        id: 'link-1',
        ticket_id: 'ticket-123',
        linked_ticket_id: 'ticket-999',
        rule: 'L1',
        strength: 'strong',
        similarity: null,
        created_at: '2026-11-16T12:05:00Z',
      },
    ];

    vi.spyOn(window, 'fetch').mockImplementation((url) => {
      const urlStr = String(url);
      if (urlStr.endsWith('/timeline')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(mockTimeline) } as Response);
      }
      if (urlStr.endsWith('/links')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve(mockLinks) } as Response);
      }
      if (urlStr.endsWith('/suggested-links')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve([]) } as Response);
      }
      if (urlStr.includes('/conversations/tickets/')) {
        return Promise.resolve({ ok: true, json: () => Promise.resolve([]) } as Response);
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve(mockTicket) } as Response);
    });

    render(
      <TicketDetailView
        ticketId="ticket-123"
        token="test-token"
        userRole="agent"
        onBack={vi.fn()}
      />
    );

    expect(await screen.findByText('OPS-100245')).toBeInTheDocument();
    expect(screen.getByText('Refund requested for cancelled flight')).toBeInTheDocument();
    expect(screen.getByText('TBOH-100245')).toBeInTheDocument();
    expect(screen.getByText('Activity Timeline')).toBeInTheDocument();
    expect(screen.getByText(/Linked Cases/i)).toBeInTheDocument();
    expect(screen.getByText('Rule L1')).toBeInTheDocument();
  });
});
