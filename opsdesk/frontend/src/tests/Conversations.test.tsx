import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { SideConversationsCard } from '../conversations/SideConversationsCard';

describe('SideConversationsCard (Phase 4 MVP-3)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  const mockConversations = [
    {
      id: 'conv-123',
      ticket_id: 'ticket-1',
      kind: 'supplier',
      subject: 'Hotel reservation verification with Hilton',
      status: 'active',
      creator_name: 'Asha Patel',
      created_at: '2026-11-17T06:00:00Z',
      recipients: [
        {
          id: 'rec-1',
          conversation_id: 'conv-123',
          kind: 'external_email',
          value: 'reservations@hilton.example.com',
          display_name: 'reservations@hilton.example.com',
          active: true,
          created_at: '2026-11-17T06:00:00Z',
        },
        {
          id: 'rec-2',
          conversation_id: 'conv-123',
          kind: 'role_ref',
          value: 'ticket_owner',
          display_name: 'Asha Patel [Ticket Owner]',
          active: true,
          created_at: '2026-11-17T06:00:00Z',
        },
      ],
      messages: [
        {
          id: 'msg-1',
          conversation_id: 'conv-123',
          visibility: 'internal',
          body: 'Internal note: please check CRS sync status before calling.',
          author_id: 'user-1',
          author_name: 'Asha Patel',
          created_at: '2026-11-17T06:05:00Z',
        },
        {
          id: 'msg-2',
          conversation_id: 'conv-123',
          visibility: 'external',
          body: 'Dear Hilton Desk, kindly confirm room allocation for TBOH-100245.',
          author_id: 'user-1',
          author_name: 'Asha Patel',
          created_at: '2026-11-17T06:10:00Z',
        },
      ],
      outbox_items: [
        {
          id: 'ob-1',
          conversation_id: 'conv-123',
          recipient: 'reservations@hilton.example.com',
          status: 'delivered',
          payload: {},
          attempts: 1,
          created_at: '2026-11-17T06:10:00Z',
        },
        {
          id: 'ob-2',
          conversation_id: 'conv-123',
          recipient: 'duty.manager@hilton.example.com',
          status: 'failed',
          payload: {},
          attempts: 1,
          error: 'Simulated connection failure',
          created_at: '2026-11-17T06:10:00Z',
        },
      ],
    },
  ];

  it('renders side conversation thread with explicit recipients, messages, and outbox', async () => {
    global.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.includes('/conversations/tickets/')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(mockConversations),
        });
      }
      return Promise.reject(new Error(`Unhandled URL: ${url}`));
    });

    render(
      <SideConversationsCard
        ticketId="ticket-1"
        ticketRef="OPS-100001"
        token="mock-token"
        userRole="agent"
      />
    );

    // Verify thread loaded
    await waitFor(() => {
      const titles = screen.getAllByText('Hotel reservation verification with Hilton');
      expect(titles.length).toBeGreaterThanOrEqual(1);
    });

    // Verify explicit recipients
    expect(screen.getAllByText('reservations@hilton.example.com').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('Asha Patel [Ticket Owner]')).toBeInTheDocument();

    // Verify Internal Note distinction (OT11)
    expect(screen.getByText('INTERNAL NOTE')).toBeInTheDocument();
    expect(
      screen.getByText('Internal note: please check CRS sync status before calling.')
    ).toBeInTheDocument();

    // Verify External Reply distinction (OT11)
    expect(screen.getByText('EXTERNAL REPLY')).toBeInTheDocument();
    expect(
      screen.getByText('Dear Hilton Desk, kindly confirm room allocation for TBOH-100245.')
    ).toBeInTheDocument();

    // Verify Outbox items and Retry button for failed delivery
    expect(screen.getByText('Outbox Delivery Track (2)')).toBeInTheDocument();
    expect(screen.getByTestId('retry-outbox-ob-2')).toBeInTheDocument();
  });
});
