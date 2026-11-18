/**
 * OpsDesk Client-Side Mock Interceptor
 * 
 * Automatically activates when the frontend is deployed standalone (e.g. on Vercel)
 * without a live Python backend connected, or when a network request receives an HTML
 * SPA fallback / 404 / 405 response.
 *
 * If a real FastAPI backend is running (e.g. on localhost or via Render/Railway proxy),
 * requests return genuine JSON and pass through completely untouched.
 */

interface MockTicket {
  id: string;
  ref: string;
  agency_id: string;
  requester_id: string | null;
  owner_id: string | null;
  owner_name: string | null;
  routing_reason?: string | null;
  tboh: string;
  title: string;
  description: string;
  priority: 'low' | 'normal' | 'high' | 'urgent';
  intent: string;
  intent_source?: string;
  status: 'new' | 'open' | 'pending' | 'escalated' | 'resolved' | 'closed';
  check_in_at: string | null;
  lcd_at: string | null;
  due_at?: string | null;
  sla_state?: string | null;
  sla_time_remaining_minutes?: number | null;
  region: string;
  urgency_score?: number;
  urgency_breakdown?: {
    priority_pts: number;
    trip_clock_pts: number;
    sla_share_pts: number;
    agency_tier_pts: number;
    hours_to_checkin: number;
    hours_to_lcd: number;
  };
  created_at: string;
}

const now = Date.now();

export const MOCK_TICKETS: MockTicket[] = [
  {
    id: 't-101',
    ref: 'TCK-2026-001',
    agency_id: 'agency-northstar',
    requester_id: 'req-1',
    owner_id: 'agent1',
    owner_name: 'Sarah Connor',
    routing_reason: 'Assigned to South-East Asia Tier-1 Flight Specialist',
    tboh: 'TBOH-100291',
    title: 'Urgent flight rescheduling - Hotel check-in today',
    description: 'Inbound carrier cancelled flight SQ-312. Passenger arriving in Bangkok in 4 hours, requires rebooking on TG-401 and hotel voucher shift.',
    priority: 'urgent',
    intent: 'flight_cancellation',
    intent_source: 'Deterministic L1 Intent Scorer',
    status: 'open',
    check_in_at: new Date(now + 4 * 3600 * 1000).toISOString(),
    lcd_at: new Date(now + 2 * 3600 * 1000).toISOString(),
    region: 'South-East Asia',
    sla_state: 'at_risk',
    sla_time_remaining_minutes: 42,
    urgency_score: 95,
    urgency_breakdown: {
      priority_pts: 40,
      trip_clock_pts: 35,
      sla_share_pts: 15,
      agency_tier_pts: 5,
      hours_to_checkin: 4,
      hours_to_lcd: 2,
    },
    created_at: new Date(now - 3600 * 1000).toISOString(),
  },
  {
    id: 't-102',
    ref: 'TCK-2026-002',
    agency_id: 'agency-northstar',
    requester_id: 'req-2',
    owner_id: 'em1',
    owner_name: 'Carlos Ruiz',
    routing_reason: 'Escalated: High-value refund threshold requires Lead approval',
    tboh: 'TBOH-100292',
    title: 'Medical emergency refund request for Mediterranean Cruise',
    description: 'Physician certificate attached. Passenger sustained emergency hospital admission. Requesting full refund waiver under Exception Policy 4.2.',
    priority: 'high',
    intent: 'refund_request',
    intent_source: 'Keyword Intent Matcher',
    status: 'escalated',
    check_in_at: new Date(now + 24 * 3600 * 1000).toISOString(),
    lcd_at: new Date(now + 18 * 3600 * 1000).toISOString(),
    region: 'Europe',
    sla_state: 'on_track',
    sla_time_remaining_minutes: 180,
    urgency_score: 82,
    created_at: new Date(now - 7200 * 1000).toISOString(),
  },
  {
    id: 't-103',
    ref: 'TCK-2026-003',
    agency_id: 'agency-bluehorizon',
    requester_id: 'req-3',
    owner_id: null,
    owner_name: null,
    routing_reason: 'Triage queue: Pending agent assignment',
    tboh: 'TBOH-100293',
    title: 'Special meal request and wheelchair assistance for DXB-JFK',
    description: 'Elderly passenger requires aisle wheelchair service and diabetic meal confirmation across both itinerary legs.',
    priority: 'normal',
    intent: 'special_request',
    intent_source: 'Rule Intent Matcher',
    status: 'new',
    check_in_at: new Date(now + 72 * 3600 * 1000).toISOString(),
    lcd_at: new Date(now + 48 * 3600 * 1000).toISOString(),
    region: 'Middle East',
    sla_state: 'on_track',
    sla_time_remaining_minutes: 720,
    urgency_score: 45,
    created_at: new Date(now - 1800 * 1000).toISOString(),
  },
  {
    id: 't-104',
    ref: 'TCK-2026-004',
    agency_id: 'agency-northstar',
    requester_id: 'req-1',
    owner_id: 'agent1',
    owner_name: 'Sarah Connor',
    routing_reason: 'Linked to TCK-2026-001 by TBOH-100291 (Rule L1)',
    tboh: 'TBOH-100291',
    title: 'Duplicate enquiry regarding Bangkok flight reschedule status',
    description: 'WhatsApp query from guest asking if hotel voucher was re-issued.',
    priority: 'high',
    intent: 'flight_cancellation',
    status: 'open',
    check_in_at: new Date(now + 4 * 3600 * 1000).toISOString(),
    lcd_at: new Date(now + 2 * 3600 * 1000).toISOString(),
    region: 'South-East Asia',
    sla_state: 'at_risk',
    sla_time_remaining_minutes: 38,
    urgency_score: 91,
    created_at: new Date(now - 900 * 1000).toISOString(),
  },
];

let mockConfigState = {
  version: 1,
  config: {
    routing_weights: {
      region: 40,
      availability: 25,
      capacity: 20,
      intent_skill: 15,
    },
    sla_hours: {
      urgent: 4,
      high: 8,
      normal: 24,
      low: 48,
    },
    retention_days: 90,
  },
};

function jsonResponse(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json',
      'X-Mock-Interceptor': 'active',
    },
  });
}

function handleMockRequest(url: string, init?: RequestInit): Response {
  const method = (init?.method || 'GET').toUpperCase();

  // 1. System Health
  if (url.endsWith('/health') || url.includes('/health?')) {
    return jsonResponse({
      status: 'ok',
      app: 'OpsDesk (Live Demo)',
      version: '0.1.0',
      database: 'SQLite (InMemory Preview)',
    });
  }

  // 2. System Configuration & Tuning (ConfigView)
  if (url.includes('/api/v1/config/history')) {
    return jsonResponse([
      {
        version: 1,
        created_at: new Date(now - 86400 * 1000).toISOString(),
        actor_name: 'Dev Admin',
        changes: { routing_weights: 'Updated region affinity to 40%' },
      },
    ]);
  }

  if (url.includes('/api/v1/config')) {
    if (method === 'POST') {
      try {
        const body = init?.body ? JSON.parse(init.body as string) : {};
        mockConfigState = {
          version: mockConfigState.version + 1,
          config: {
            ...mockConfigState.config,
            ...body,
          },
        };
        return jsonResponse({ success: true, version: mockConfigState.version });
      } catch {
        return jsonResponse({ success: true, version: mockConfigState.version + 1 });
      }
    }
    return jsonResponse(mockConfigState);
  }

  // 3. Operational Queues (QueuesView)
  if (url.includes('/api/v1/queues')) {
    return jsonResponse({
      triage: MOCK_TICKETS,
      my_queue: MOCK_TICKETS.slice(0, 2),
      by_region: MOCK_TICKETS,
      by_intent: MOCK_TICKETS,
      linked_cases: [MOCK_TICKETS[0], MOCK_TICKETS[3]],
      escalation: MOCK_TICKETS.filter((t) => t.status === 'escalated'),
    });
  }

  // 4. Ticket Details, Timeline, Links
  if (url.includes('/api/v1/tickets/')) {
    const ticketId = url.split('/tickets/')[1]?.split('/')[0]?.split('?')[0];
    const ticket = MOCK_TICKETS.find((t) => t.id === ticketId) || MOCK_TICKETS[0];

    if (url.includes('/timeline')) {
      return jsonResponse([
        {
          id: 'evt-1',
          type: 'ticket_created',
          summary: 'Ticket received via API',
          created_at: ticket.created_at,
        },
        {
          id: 'evt-2',
          type: 'assigned',
          summary: `Assigned to ${ticket.owner_name || 'Triage'}`,
          created_at: new Date(now - 1200 * 1000).toISOString(),
        },
      ]);
    }

    if (url.includes('/links')) {
      return jsonResponse([
        {
          id: 'lnk-1',
          ticket_id: ticket.id,
          linked_ticket_id: 't-104',
          rule: 'L1',
          strength: 'exact_pnr_match',
          created_at: new Date(now - 900 * 1000).toISOString(),
        },
      ]);
    }

    if (url.includes('/suggested-links')) {
      return jsonResponse([]);
    }

    if (url.includes('/themes')) {
      return jsonResponse([]);
    }

    return jsonResponse(ticket);
  }

  // 5. Ticket List
  if (url.includes('/api/v1/tickets')) {
    return jsonResponse(MOCK_TICKETS);
  }

  // 6. Insights & Themes (InsightsView)
  if (url.includes('/api/v1/insights/themes')) {
    return jsonResponse({
      themes: [
        {
          id: 'thm-1',
          name: 'Flight Cancellation Surge (SQ / TG)',
          count_this_week: 24,
          count_last_week: 11,
          percent_change: 118,
          distinct_agencies_affected: 6,
          product_or_bug_link: 'PROD-8120',
          sample_tickets: [
            {
              id: 't-101',
              ref: 'TCK-2026-001',
              title: 'Urgent flight rescheduling - Hotel check-in today',
              tboh: 'TBOH-100291',
              priority: 'urgent',
              status: 'open',
              created_at: new Date(now - 3600 * 1000).toISOString(),
            },
          ],
        },
        {
          id: 'thm-2',
          name: 'Medical Exception & Cruise Waivers',
          count_this_week: 16,
          count_last_week: 14,
          percent_change: 14,
          distinct_agencies_affected: 4,
          product_or_bug_link: null,
          sample_tickets: [
            {
              id: 't-102',
              ref: 'TCK-2026-002',
              title: 'Medical emergency refund request for Mediterranean Cruise',
              tboh: 'TBOH-100292',
              priority: 'high',
              status: 'escalated',
              created_at: new Date(now - 7200 * 1000).toISOString(),
            },
          ],
        },
      ],
    });
  }

  // 7. Users Admin (UsersAdminView)
  if (url.includes('/api/v1/admin/users')) {
    return jsonResponse([
      {
        id: 'u-1',
        name: 'Sarah Connor',
        email: 'agent1@opsdesk.example.test',
        role: 'agent',
        agency_id: null,
        agency_name: 'Internal Operations',
        regions: ['South-East Asia', 'Europe'],
        skills: ['flight_cancellation', 'rescheduling'],
        availability: 'active',
        capacity: 5,
        active: true,
      },
      {
        id: 'u-2',
        name: 'Carlos Ruiz',
        email: 'em1@opsdesk.example.test',
        role: 'escalation_manager',
        agency_id: null,
        agency_name: 'Internal Operations',
        regions: ['Europe', 'Americas'],
        skills: ['refund_request', 'disruptions'],
        availability: 'active',
        capacity: 4,
        active: true,
      },
      {
        id: 'u-3',
        name: 'Elena Rostova',
        email: 'lead@opsdesk.example.test',
        role: 'lead',
        agency_id: null,
        agency_name: 'Internal Operations',
        regions: ['All'],
        skills: ['supervisor', 'save_window'],
        availability: 'active',
        capacity: 2,
        active: true,
      },
      {
        id: 'u-4',
        name: 'Dev Admin',
        email: 'admin@opsdesk.example.test',
        role: 'admin',
        agency_id: null,
        agency_name: 'Internal Operations',
        regions: ['All'],
        skills: ['system_admin', 'config'],
        availability: 'active',
        capacity: 0,
        active: true,
      },
      {
        id: 'u-5',
        name: 'John Requester',
        email: 'requester@northstar.example.test',
        role: 'requester',
        agency_id: 'agency-northstar',
        agency_name: 'Northstar Travel Agency',
        regions: ['South-East Asia'],
        skills: [],
        availability: 'active',
        capacity: 0,
        active: true,
      },
    ]);
  }

  // 8. Demo Accounts
  if (url.includes('/api/v1/auth/demo-accounts')) {
    return jsonResponse({
      accounts: [
        { role: 'agent', email: 'agent1@opsdesk.example.test', name: 'Sarah Connor' },
        { role: 'escalation_manager', email: 'em1@opsdesk.example.test', name: 'Carlos Ruiz' },
        { role: 'lead', email: 'lead@opsdesk.example.test', name: 'Elena Rostova' },
        { role: 'admin', email: 'admin@opsdesk.example.test', name: 'Dev Admin' },
        { role: 'requester', email: 'requester@northstar.example.test', name: 'John Requester' },
      ],
    });
  }

  // 9. Audit Trail (AuditView)
  if (url.includes('/api/v1/audit')) {
    return jsonResponse({
      items: [
        {
          id: 'aud-1',
          actor_id: 'u-4',
          actor_name: 'Dev Admin',
          action: 'config_updated',
          object_type: 'system_config',
          object_id: 'v1',
          metadata: { version: 1, routing_weights_adjusted: true },
          created_at: new Date(now - 1800 * 1000).toISOString(),
        },
        {
          id: 'aud-2',
          actor_id: 'u-1',
          actor_name: 'Sarah Connor',
          action: 'status_transition',
          object_type: 'ticket',
          object_id: 't-101',
          metadata: { from: 'new', to: 'open' },
          created_at: new Date(now - 3600 * 1000).toISOString(),
        },
      ],
    });
  }

  // 10. Reports & Export Count (ReportsView)
  if (url.includes('/api/v1/data/export/count')) {
    return jsonResponse({ count: 76 });
  }

  // 11. SLA Simulation Clock & SLA Tickets
  if (url.includes('/api/v1/sla/clock')) {
    return jsonResponse({
      current_time: new Date().toISOString(),
      simulated: false,
    });
  }

  if (url.includes('/api/v1/sla/tickets')) {
    return jsonResponse(
      MOCK_TICKETS.map((t) => ({
        ticket_id: t.id,
        ticket_ref: t.ref,
        title: t.title,
        priority: t.priority,
        state: t.sla_state || 'on_track',
        time_remaining_minutes: t.sla_time_remaining_minutes || 60,
        percent_consumed: t.sla_state === 'at_risk' ? 82 : 45,
        breach_at: new Date(now + 3600 * 1000).toISOString(),
      })),
    );
  }

  if (url.includes('/api/v1/sla/escalations')) {
    return jsonResponse([
      {
        id: 'esc-1',
        ticket_id: 't-102',
        ticket_ref: 'TCK-2026-002',
        ticket_title: 'Medical emergency refund request for Mediterranean Cruise',
        ticket_priority: 'high',
        from_owner_id: 'agent1',
        from_owner_name: 'Sarah Connor',
        manager_id: 'em1',
        manager_name: 'Carlos Ruiz',
        reason_code: 'policy_exception_required',
        note: 'Passenger hospitalized in Athens. Waiver requested under Policy 4.2.',
        created_at: new Date(now - 7200 * 1000).toISOString(),
        returned_at: null,
      },
    ]);
  }

  // 12. Intake Review & Cost Analysis
  if (url.includes('/api/v1/intake/items')) {
    return jsonResponse([
      {
        id: 'intake-1',
        ref: 'TCK-2026-001',
        ticket_id: 't-101',
        title: 'Urgent flight rescheduling - Hotel check-in today',
        tboh: 'TBOH-100291',
        intake_color: 'yellow',
        intake_score: 40,
        intake_status: 'held',
        reasons: ['Repeated submission within 30m window (Capped by Invariant OT22)'],
        created_at: new Date(now - 3600 * 1000).toISOString(),
      },
      {
        id: 'intake-2',
        ref: 'TCK-2026-002',
        ticket_id: 't-102',
        title: 'Medical emergency refund request for Mediterranean Cruise',
        tboh: 'TBOH-100292',
        intake_color: 'green',
        intake_score: 0,
        intake_status: 'passed',
        reasons: [],
        created_at: new Date(now - 7200 * 1000).toISOString(),
      },
    ]);
  }

  if (url.includes('/api/v1/admin/cost-analysis')) {
    return jsonResponse({
      total_cost: 0.0034,
      ticket_count: 76,
      savings_vs_zendesk_percent: 99.7,
      currency: 'USD',
    });
  }

  // 13. Dashboard Summary
  if (url.includes('/api/v1/dashboard/summary')) {
    return jsonResponse({
      queue_counts: {
        total_active: 4,
        triage: 1,
        assigned: 2,
        my_queue: 2,
        escalated: 1,
        resolved: 0,
        closed: 0,
      },
      sla_health: {
        on_track: 2,
        at_risk: 2,
        breached: 0,
      },
      priority_breakdown: {
        urgent: 1,
        high: 2,
        normal: 1,
        low: 0,
      },
    });
  }

  // Fallback for any other API endpoint (returns array so array methods never fail)
  return jsonResponse([]);
}

// Install interceptor in browser environment
if (typeof window !== 'undefined' && typeof window.fetch === 'function') {
  const originalFetch = window.fetch;

  window.fetch = async function (input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;

    // Only inspect our API calls
    if (url.includes('/api/') || url.endsWith('/health') || url.includes('/health?')) {
      try {
        const response = await originalFetch(input, init);
        const contentType = response.headers.get('content-type') || '';

        // If backend returned legitimate JSON, let it pass through directly
        if (response.ok && contentType.includes('application/json')) {
          return response;
        }

        // If response is HTML (Vercel rewrite to index.html) or status 405 (POST on static) or 404
        if (
          !response.ok ||
          contentType.includes('text/html') ||
          response.status === 405 ||
          response.status === 404
        ) {
          return handleMockRequest(url, init);
        }

        return response;
      } catch {
        // Network error (offline or server not reachable)
        return handleMockRequest(url, init);
      }
    }

    return originalFetch(input, init);
  };
}
