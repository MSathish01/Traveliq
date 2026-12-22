import React, { useState, useEffect } from 'react';
import { StatusBadge } from '../foundation/StatusBadge';
import { LoadingSpinner } from '../foundation/LoadingSpinner';
import {
  ArrowLeft,
  Link2,
  Unlink,
  Clock,
  Sparkles,
  Compass,
  RotateCcw,
  ArrowRightLeft,
  ShieldAlert,
  Tag,
} from 'lucide-react';
import { SideConversationsCard } from '../conversations/SideConversationsCard';
import { TransferTicketDialog } from '../conversations/TransferTicketDialog';
import { SlaBadge } from '../sla/SlaBadge';
import { EscalateTicketDialog } from '../sla/EscalateTicketDialog';
import { TripClockUrgencyCard } from './TripClockUrgencyCard';
import { CaseMemoryCard } from './CaseMemoryCard';
import { NextDeadlineCard } from './NextDeadlineCard';

export interface TicketData {
  id: string;
  ref: string;
  agency_id: string;
  requester_id: string | null;
  owner_id: string | null;
  owner_name?: string | null;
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
  themes?: string[];
  region: string;
  urgency_score?: number;
  urgency_breakdown?: {
    priority_pts?: number;
    trip_clock_pts?: number;
    sla_share_pts?: number;
    agency_tier_pts?: number;
    hours_to_checkin?: number | null;
    hours_to_lcd?: number | null;
  };
  next_deadline?: {
    has_deadline: boolean;
    deadline_type: string | null;
    deadline_at: string | null;
    hours_until: number;
    display_text: string;
  };
  save_window_active?: boolean;
  save_window_breach_minutes?: number | null;
  intake_status?: string;
  intake_score?: number;
  intake_color?: string;
  intake_reasons?: string[];
  created_at: string;
  updated_at: string;
  closed_at: string | null;
}

export interface TimelineEventData {
  id: string;
  ticket_id: string;
  actor_id: string | null;
  type: string;
  summary: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface TicketLinkData {
  id: string;
  ticket_id: string;
  linked_ticket_id: string;
  rule: string;
  strength: string;
  similarity: number | null;
  created_at: string;
}

export interface SuggestedLinkData {
  ticket_id: string;
  rule: string;
  strength: string;
  reason: string;
  ref: string;
  title: string;
  tboh: string;
  intent: string;
  created_at: string;
}

interface TicketDetailViewProps {
  ticketId: string;
  token: string;
  userRole: string;
  onBack: () => void;
  onTicketUpdated?: () => void;
}

export const TicketDetailView: React.FC<TicketDetailViewProps> = ({
  ticketId,
  token,
  userRole,
  onBack,
  onTicketUpdated,
}) => {
  const [ticket, setTicket] = useState<TicketData | null>(null);
  const [timeline, setTimeline] = useState<TimelineEventData[]>([]);
  const [links, setLinks] = useState<TicketLinkData[]>([]);
  const [suggestedLinks, setSuggestedLinks] = useState<SuggestedLinkData[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [manualLinkId, setManualLinkId] = useState('');
  const [showTransferModal, setShowTransferModal] = useState(false);
  const [showEscalateModal, setShowEscalateModal] = useState(false);
  const [slaState, setSlaState] = useState<{
    state: string;
    window_minutes: number;
    time_remaining_minutes: number;
    percent_consumed: number;
  } | null>(null);
  const [ticketThemes, setTicketThemes] = useState<Array<{ id: string; name: string }>>([]);
  const [newThemeInput, setNewThemeInput] = useState('');
  const [taggingTheme, setTaggingTheme] = useState(false);

  const fetchTicketDetails = async () => {
    try {
      setLoading(true);
      setError(null);

      // Fetch ticket, timeline, links, and suggested links in parallel
      const [ticketRes, timelineRes, linksRes, suggestedRes] = await Promise.all([
        fetch(`/api/v1/tickets/${ticketId}`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`/api/v1/tickets/${ticketId}/timeline`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`/api/v1/tickets/${ticketId}/links`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`/api/v1/tickets/${ticketId}/suggested-links`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);

      if (!ticketRes.ok) throw new Error('Unable to fetch ticket details.');
      const ticketData = await ticketRes.json();
      setTicket(ticketData);

      if (timelineRes.ok) {
        setTimeline(await timelineRes.json());
      }
      if (linksRes.ok) {
        setLinks(await linksRes.json());
      }
      if (suggestedRes.ok) {
        setSuggestedLinks(await suggestedRes.json());
      }

      // Fetch SLA status
      fetch(`/api/v1/sla/tickets/${ticketId}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => {
          if (data) setSlaState(data);
        })
        .catch(() => {});

      // Fetch Themes (OT16)
      fetch(`/api/v1/tickets/${ticketId}/themes`, {
        headers: { Authorization: `Bearer ${token}` },
      })
        .then((res) => (res.ok ? res.json() : []))
        .then((themes) => {
          if (Array.isArray(themes)) setTicketThemes(themes);
        })
        .catch(() => {});
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error loading ticket');
    } finally {
      setLoading(false);
    }
  };

  const handleAddThemeTag = async (themeName: string) => {
    if (!themeName.trim()) return;
    try {
      setTaggingTheme(true);
      const res = await fetch(`/api/v1/tickets/${ticketId}/themes`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ theme_name: themeName.trim() }),
      });
      if (res.ok) {
        const updated = await res.json();
        setTicketThemes(updated);
        setNewThemeInput('');
      }
    } catch {
      // Ignored
    } finally {
      setTaggingTheme(false);
    }
  };

  const handleRemoveThemeTag = async (themeId: string) => {
    try {
      const res = await fetch(`/api/v1/tickets/${ticketId}/themes/${themeId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setTicketThemes((prev) => prev.filter((t) => t.id !== themeId));
      }
    } catch {
      // Ignored
    }
  };

  const handleReturnEscalation = async () => {
    try {
      setActionLoading(true);
      const res = await fetch(`/api/v1/tickets/${ticketId}/escalation/return`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ note: 'Returned to operations from manager queue.' }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Failed to return ticket from escalation');
      }
      await fetchTicketDetails();
      onTicketUpdated?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error returning ticket');
    } finally {
      setActionLoading(false);
    }
  };

  useEffect(() => {
    void fetchTicketDetails();
  }, [ticketId]);

  const handleStatusTransition = async (newStatus: string) => {
    setActionLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1/tickets/${ticketId}/status`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ status: newStatus }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data?.detail ?? data?.error?.message ?? 'Failed to update status');
      }
      await fetchTicketDetails();
      onTicketUpdated?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Status update failed');
    } finally {
      setActionLoading(false);
    }
  };

  const handleLinkTicket = async (targetTicketId: string, rule = 'manual', strength = 'medium') => {
    setActionLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1/tickets/${ticketId}/links`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          linked_ticket_id: targetTicketId,
          rule,
          strength,
        }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data?.detail ?? data?.error?.message ?? 'Failed to link ticket');
      }
      setManualLinkId('');
      await fetchTicketDetails();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Linking failed');
    } finally {
      setActionLoading(false);
    }
  };

  const handleUnlinkTicket = async (linkId: string) => {
    setActionLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1/tickets/${ticketId}/links/${linkId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data?.detail ?? data?.error?.message ?? 'Failed to unlink ticket');
      }
      await fetchTicketDetails();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unlinking failed');
    } finally {
      setActionLoading(false);
    }
  };

  const handleUnassignTicket = async () => {
    setActionLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1/tickets/${ticketId}/unassign`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data?.detail ?? data?.error?.message ?? 'Failed to unassign ticket');
      }
      await fetchTicketDetails();
      onTicketUpdated?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unassign failed');
    } finally {
      setActionLoading(false);
    }
  };

  const handleReRoute = async () => {
    setActionLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1/routing/tickets/${ticketId}/route`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data?.detail ?? data?.error?.message ?? 'Failed to route ticket');
      }
      await fetchTicketDetails();
      onTicketUpdated?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Routing evaluation failed');
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center p-12">
        <LoadingSpinner label="Loading ticket workspace..." />
      </div>
    );
  }

  if (!ticket) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
        <p className="font-semibold">Ticket not found or inaccessible.</p>
        <button
          onClick={onBack}
          className="mt-3 inline-flex items-center text-sm font-medium text-rose-700 underline"
        >
          <ArrowLeft className="mr-1 h-4 w-4" /> Go back
        </button>
      </div>
    );
  }

  // Allowed transitions per Section 4.2
  const allowedTransitions: Record<string, string[]> = {
    new: ['open'],
    open: ['pending', 'escalated'],
    pending: ['open', 'escalated', 'resolved'],
    escalated: ['pending', 'resolved'],
    resolved: ['open', 'closed'],
    closed: [],
  };

  const nextStatusOptions = allowedTransitions[ticket.status] || [];

  return (
    <div className="space-y-6">
      {/* Top Header / Back Nav */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <button
          onClick={onBack}
          className="inline-flex items-center text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="mr-1.5 h-4 w-4" />
          Back to tickets
        </button>

        {/* State Transition Actions (OT02) */}
        {nextStatusOptions.length > 0 && userRole !== 'requester' && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-slate-500">Move status:</span>
            {nextStatusOptions
              .filter((statusOption) => statusOption !== 'escalated')
              .map((statusOption) => (
              <button
                key={statusOption}
                onClick={() => handleStatusTransition(statusOption)}
                disabled={actionLoading}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold capitalize text-slate-700 shadow-sm transition hover:bg-slate-50 hover:text-blue-700 disabled:opacity-50"
              >
                {statusOption === 'open' && 'Open ticket'}
                {statusOption === 'pending' && 'Mark Pending'}
                {statusOption === 'resolved' && 'Resolve'}
                {statusOption === 'closed' && 'Close ticket'}
              </button>
            ))}

            {ticket.status !== 'escalated' && ticket.status !== 'closed' && (
              <button
                onClick={() => setShowEscalateModal(true)}
                disabled={actionLoading}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs font-bold text-rose-700 shadow-sm transition hover:bg-rose-100 disabled:opacity-50"
                data-testid="escalate-ticket-button"
              >
                <ShieldAlert className="h-3.5 w-3.5 text-rose-600" />
                <span>Escalate</span>
              </button>
            )}
          </div>
        )}
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {/* Ticket Main Card */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="font-mono text-lg font-bold text-blue-700">{ticket.ref}</span>
            <StatusBadge status={ticket.status} size="md" />
            {(slaState?.state || ticket.sla_state) && (
              <SlaBadge
                state={slaState?.state || ticket.sla_state || undefined}
                timeRemainingMinutes={slaState?.time_remaining_minutes ?? ticket.sla_time_remaining_minutes}
                percentConsumed={slaState?.percent_consumed}
                showDetails
              />
            )}
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold uppercase text-slate-600">
              {ticket.priority} priority
            </span>
          </div>

          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Clock className="h-3.5 w-3.5" />
            Created {new Date(ticket.created_at).toLocaleString()}
          </div>
        </div>

        <div className="mt-4">
          <h2 className="text-xl font-bold text-slate-900">{ticket.title}</h2>
          <p className="mt-2 whitespace-pre-line text-sm text-slate-700">{ticket.description}</p>
        </div>

        {/* Escalation Queue Alert Banner (OT14) */}
        {ticket.status === 'escalated' && (
          <div className="mt-4 p-4 bg-rose-50 border border-rose-200 rounded-lg flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <ShieldAlert className="w-5 h-5 text-rose-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-bold text-rose-900">
                  This ticket is escalated to the Senior Manager Queue
                </p>
                <p className="text-xs text-rose-700">
                  Current Owner: <span className="font-semibold">{ticket.owner_name || 'Escalation Desk'}</span>
                </p>
              </div>
            </div>
            {['escalation_manager', 'lead', 'admin'].includes(userRole) && (
              <button
                onClick={handleReturnEscalation}
                disabled={actionLoading}
                className="px-3.5 py-1.5 bg-white border border-rose-300 text-rose-700 hover:bg-rose-100 rounded-md text-xs font-bold shadow-sm transition"
                data-testid="return-escalation-button"
              >
                Return to Operations
              </button>
            )}
          </div>
        )}

        {/* Context Fields Card (OT01) */}
        <div className="mt-6 grid grid-cols-2 gap-4 rounded-lg border border-slate-100 bg-slate-50 p-4 sm:grid-cols-4">
          <div>
            <span className="text-xs font-medium text-slate-500">TBOH Reference</span>
            <p className="mt-0.5 font-mono text-sm font-semibold text-slate-900">{ticket.tboh}</p>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-500">Intent Taxonomy</span>
            <div className="mt-0.5 flex items-center gap-1.5">
              <span className="text-sm font-semibold capitalize text-slate-900">
                {ticket.intent.replace(/_/g, ' ')}
              </span>
              {ticket.intent_source && (
                <span className="rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-medium text-blue-700">
                  {ticket.intent_source}
                </span>
              )}
            </div>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-500">Check-in Date</span>
            <p className="mt-0.5 text-sm font-medium text-slate-900">
              {ticket.check_in_at ? new Date(ticket.check_in_at).toLocaleDateString() : 'Not set'}
            </p>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-500">LCD (Last Cancel Date)</span>
            <p className="mt-0.5 text-sm font-medium text-slate-900">
              {ticket.lcd_at ? new Date(ticket.lcd_at).toLocaleDateString() : 'Not set'}
            </p>
          </div>
        </div>

        {/* Routing & Ownership Card (OT06, OT07) */}
        {userRole !== 'requester' && (
          <div className="mt-4 rounded-lg border border-blue-100 bg-blue-50/50 p-4">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <Compass className="h-4 w-4 text-blue-700" />
                  <span className="text-xs font-bold uppercase tracking-wider text-blue-900">
                    Routing & Ownership
                  </span>
                </div>
                <p className="mt-1 text-sm font-semibold text-slate-800">
                  Current Owner: <span className="text-blue-700">{ticket.owner_name || 'Unassigned (in Triage)'}</span>
                </p>
                {ticket.routing_reason && (
                  <p className="mt-0.5 text-xs text-slate-600">
                    <span className="font-semibold">Reason:</span> {ticket.routing_reason}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => setShowTransferModal(true)}
                  disabled={actionLoading}
                  className="inline-flex items-center gap-1 rounded border border-indigo-300 bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
                  data-testid="transfer-ticket-button"
                >
                  <ArrowRightLeft className="h-3 w-3" />
                  Transfer
                </button>
                <button
                  onClick={handleReRoute}
                  disabled={actionLoading}
                  className="inline-flex items-center gap-1 rounded border border-blue-300 bg-white px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-50 disabled:opacity-50"
                >
                  <RotateCcw className="h-3 w-3" />
                  Re-evaluate
                </button>
                {ticket.owner_id && (
                  <button
                    onClick={handleUnassignTicket}
                    disabled={actionLoading}
                    className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                  >
                    Unassign
                  </button>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left Column: Side Conversations & Activity Timeline */}
        <div className="space-y-6 lg:col-span-2">
          {/* Side Conversations Card (OT09, OT10, OT11) */}
          <SideConversationsCard
            ticketId={ticket.id}
            ticketRef={ticket.ref}
            token={token}
            userRole={userRole}
          />

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-900">
              <Clock className="h-4 w-4 text-blue-600" />
              Activity Timeline
            </h3>

            {timeline.length === 0 ? (
              <p className="text-sm text-slate-500">No activity logged yet.</p>
            ) : (
              <div className="relative border-l-2 border-slate-200 pl-4 space-y-6">
                {timeline.map((event) => (
                  <div key={event.id} className="relative">
                    <div className="absolute -left-[23px] top-1 h-3 w-3 rounded-full border-2 border-white bg-blue-600" />
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-slate-900">{event.summary}</span>
                        <span className="text-[11px] text-slate-400">
                          {new Date(event.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                      <p className="mt-0.5 text-xs text-slate-500">
                        Type: <code className="text-blue-700">{event.type}</code>
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Urgency (OT15), Linked Cases & Case Memory (OT28) */}
        <div className="space-y-6">
          {/* Trip-Clock Urgency Card (Phase 8A & OT15) - internal ops roles only */}
          {userRole !== 'requester' && (
            <TripClockUrgencyCard
              urgencyScore={ticket.urgency_score}
              urgencyBreakdown={ticket.urgency_breakdown}
              saveWindowActive={ticket.save_window_active}
              saveWindowBreachMinutes={ticket.save_window_breach_minutes}
              slaState={slaState?.state || ticket.sla_state}
              onEscalateClick={() => setShowEscalateModal(true)}
            />
          )}

          {/* T1: Next Deadline Card - Travel Deadlines */}
          <NextDeadlineCard
            checkInAt={ticket.check_in_at}
            lcdAt={ticket.lcd_at}
            nextDeadline={ticket.next_deadline}
            urgencyScore={ticket.urgency_score}
            urgencyBreakdown={ticket.urgency_breakdown}
          />

          {/* Linked Cases Panel */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Link2 className="h-4 w-4 text-blue-600" />
                Linked Cases ({links.length})
              </h3>
            </div>

            {links.length === 0 ? (
              <p className="text-xs text-slate-500">No linked tickets.</p>
            ) : (
              <div className="space-y-2.5">
                {links.map((link) => (
                  <div
                    key={link.id}
                    className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-2.5"
                  >
                    <div>
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono text-xs font-bold text-slate-800">
                          {link.linked_ticket_id.slice(0, 8)}...
                        </span>
                        <span className="rounded bg-blue-50 px-1.5 py-0.5 text-[10px] font-semibold text-blue-700">
                          Rule {link.rule}
                        </span>
                        <span className="rounded bg-slate-200 px-1 py-0.5 text-[10px] text-slate-700">
                          {link.strength}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-500">
                        Linked {new Date(link.created_at).toLocaleDateString()}
                      </p>
                    </div>

                    {userRole !== 'requester' && (
                      <button
                        onClick={() => handleUnlinkTicket(link.id)}
                        disabled={actionLoading}
                        title="Unlink ticket"
                        className="rounded p-1 text-slate-400 hover:bg-slate-200 hover:text-rose-600 disabled:opacity-50"
                      >
                        <Unlink className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}

            {/* Manual Link Input */}
            {userRole !== 'requester' && (
              <div className="mt-4 pt-3 border-t border-slate-100">
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Manual Link (UUID)
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={manualLinkId}
                    onChange={(e) => setManualLinkId(e.target.value)}
                    placeholder="Ticket UUID"
                    className="w-full rounded border border-slate-300 px-2.5 py-1 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                  <button
                    onClick={() => manualLinkId && handleLinkTicket(manualLinkId.trim())}
                    disabled={!manualLinkId || actionLoading}
                    className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                  >
                    Link
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Themes Panel (OT16) - internal ops roles only */}
          {userRole !== 'requester' && (
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-1.5 text-sm font-semibold text-slate-800">
                <Tag className="h-4 w-4 text-blue-600" />
                Operational Themes ({ticketThemes.length})
              </h3>
              <span className="text-[10px] text-slate-400 font-medium">Auto &amp; Agent Tagged</span>
            </div>

            {ticketThemes.length === 0 ? (
              <p className="text-xs text-slate-400">No themes tagged yet.</p>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {ticketThemes.map((th) => (
                  <span
                    key={th.id}
                    className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-700 border border-blue-200"
                  >
                    <span>{th.name}</span>
                    {userRole !== 'requester' && (
                      <button
                        onClick={() => handleRemoveThemeTag(th.id)}
                        className="text-blue-400 hover:text-blue-700"
                        title="Remove tag"
                      >
                        &times;
                      </button>
                    )}
                  </span>
                ))}
              </div>
            )}

            {userRole !== 'requester' && (
              <div className="pt-2 border-t border-slate-100 flex gap-2">
                <input
                  type="text"
                  value={newThemeInput}
                  onChange={(e) => setNewThemeInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleAddThemeTag(newThemeInput)}
                  placeholder="e.g. refund delay"
                  className="w-full rounded border border-slate-300 px-2 py-1 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
                <button
                  onClick={() => handleAddThemeTag(newThemeInput)}
                  disabled={!newThemeInput.trim() || taggingTheme}
                  className="rounded bg-slate-800 px-2.5 py-1 text-xs font-semibold text-white hover:bg-slate-900 disabled:opacity-50"
                >
                  + Tag
                </button>
              </div>
            )}
          </div>
          )}

          {/* Suggested Links Panel (OT04 Rule L3) - internal ops roles only */}
          {userRole !== 'requester' && (
          <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-5 shadow-sm">
            <h3 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-amber-900">
              <Sparkles className="h-4 w-4 text-amber-600" />
              Suggested Links ({suggestedLinks.length})
            </h3>
            <p className="mb-3 text-[11px] text-amber-800">
              Rule L3 candidates: same agency tickets within 7 days.
            </p>

            {suggestedLinks.length === 0 ? (
              <p className="text-xs text-amber-700">No suggestions found.</p>
            ) : (
              <div className="space-y-2">
                {suggestedLinks.map((sugg) => (
                  <div
                    key={sugg.ticket_id}
                    className="rounded-lg border border-amber-200 bg-white p-2.5"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs font-bold text-slate-900">{sugg.ref}</span>
                      <button
                        onClick={() => handleLinkTicket(sugg.ticket_id, sugg.rule, sugg.strength)}
                        disabled={actionLoading}
                        className="rounded bg-amber-600 px-2 py-0.5 text-[11px] font-semibold text-white hover:bg-amber-700 disabled:opacity-50"
                      >
                        + Link
                      </button>
                    </div>
                    <p className="mt-1 line-clamp-1 text-xs text-slate-700">{sugg.title}</p>
                    <div className="mt-1 flex items-center gap-2 text-[10px] text-slate-500">
                      <span>TBOH: {sugg.tboh}</span>
                      <span>Intent: {sugg.intent}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          )}

          {/* Case Memory & Story So Far (OT28) - internal ops roles only */}
          {userRole !== 'requester' && (
          <CaseMemoryCard
            ticketId={ticket.id}
            token={token}
            onSelectTicket={(targetId) => {
              // Can select or navigate to matched ticket
              window.location.hash = `#ticket-${targetId}`;
            }}
          />
          )}
        </div>
      </div>
      {/* Transfer Ticket Dialog (OT10) */}
      {showTransferModal && (
        <TransferTicketDialog
          ticketId={ticket.id}
          currentOwnerName={ticket.owner_name}
          token={token}
          onClose={() => setShowTransferModal(false)}
          onTransferred={() => {
            fetchTicketDetails();
            onTicketUpdated?.();
          }}
        />
      )}

      {/* Escalate Ticket Dialog (OT14) */}
      {showEscalateModal && (
        <EscalateTicketDialog
          ticketId={ticket.id}
          ticketRef={ticket.ref}
          token={token}
          onClose={() => setShowEscalateModal(false)}
          onEscalated={() => {
            fetchTicketDetails();
            onTicketUpdated?.();
          }}
        />
      )}
    </div>
  );
};
