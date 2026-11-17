import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { QueuesView } from '../queues/QueuesView';

describe('QueuesView Component', () => {
  it('renders all 5 queue tabs (Triage, My Queue, By Region, By Intent, Linked Cases) and switches feeds', async () => {
    const mockQueuesData = {
      triage: [
        {
          id: 'triage-1',
          ref: 'OPS-111111',
          agency_id: 'agency-1',
          requester_id: 'user-1',
          owner_id: null,
          owner_name: null,
          tboh: 'TBOH-111111',
          title: 'Unassigned Emergency Booking',
          description: 'Guest denied room',
          priority: 'urgent',
          intent: 'check_in_issue',
          region: 'South-East Asia',
          status: 'new',
          created_at: '2026-11-17T00:00:00Z',
          updated_at: '2026-11-17T00:00:00Z',
          closed_at: null,
        },
      ],
      my_queue: [
        {
          id: 'my-1',
          ref: 'OPS-222222',
          agency_id: 'agency-1',
          requester_id: 'user-1',
          owner_id: 'agent-1',
          owner_name: 'Priya R.',
          tboh: 'TBOH-222222',
          title: 'Refund Case assigned to Me',
          description: 'Awaiting supplier confirmation',
          priority: 'high',
          intent: 'refund',
          region: 'South-East Asia',
          status: 'open',
          created_at: '2026-11-17T01:00:00Z',
          updated_at: '2026-11-17T01:00:00Z',
          closed_at: null,
        },
      ],
      by_region: [],
      by_intent: [],
      linked_cases: [],
    };

    vi.spyOn(window, 'fetch').mockImplementation(() =>
      Promise.resolve({
        ok: true,
        json: () => Promise.resolve(mockQueuesData),
      } as Response)
    );

    const onSelectTicketMock = vi.fn();

    render(
      <QueuesView
        token="test-token"
        userRole="agent"
        onSelectTicket={onSelectTicketMock}
      />
    );

    // Verify 5 tabs
    expect(await screen.findByRole('button', { name: /Triage/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /My Queue/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /By Region/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /By Intent/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Linked Cases/i })).toBeInTheDocument();

    // Verify triage ticket is shown by default
    expect(await screen.findByText('OPS-111111')).toBeInTheDocument();
    expect(screen.getByText('Unassigned Emergency Booking')).toBeInTheDocument();

    // Switch to My Queue tab
    fireEvent.click(screen.getByRole('button', { name: /My Queue/i }));

    // Verify My Queue ticket is rendered
    expect(await screen.findByText('OPS-222222')).toBeInTheDocument();
    expect(screen.getByText('Refund Case assigned to Me')).toBeInTheDocument();

    // Click ticket triggers selection
    fireEvent.click(screen.getByText('OPS-222222'));
    expect(onSelectTicketMock).toHaveBeenCalledWith('my-1');
  });
});
