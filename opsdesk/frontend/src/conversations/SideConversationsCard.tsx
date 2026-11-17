import React, { useState, useEffect } from 'react';
import {
  MessageSquare,
  Lock,
  Send,
  Plus,
  RefreshCw,
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Clock,
  User,
  Globe,
  Shield,
  X,
  Mail,
} from 'lucide-react';
import { StatusBadge } from '../foundation/StatusBadge';

export interface Recipient {
  id: string;
  conversation_id: string;
  kind: 'external_email' | 'internal_user' | 'role_ref';
  value: string;
  resolved_value?: string | null;
  display_name?: string | null;
  active: boolean;
  created_at: string;
}

export interface SideMessage {
  id: string;
  conversation_id: string;
  visibility: 'internal' | 'external';
  body: string;
  author_id?: string | null;
  author_name?: string | null;
  created_at: string;
}

export interface OutboxItem {
  id: string;
  conversation_id?: string | null;
  recipient: string;
  status: 'queued' | 'sent' | 'delivered' | 'failed';
  payload: Record<string, unknown>;
  attempts: number;
  error?: string | null;
  created_at: string;
  sent_at?: string | null;
}

export interface SideConversation {
  id: string;
  ticket_id: string;
  kind: 'supplier' | 'agency' | 'internal';
  subject: string;
  status: string;
  creator_name?: string | null;
  created_at: string;
  recipients: Recipient[];
  messages: SideMessage[];
  outbox_items: OutboxItem[];
}

interface SideConversationsCardProps {
  ticketId: string;
  ticketRef: string;
  token: string;
  userRole: string;
}

export const SideConversationsCard: React.FC<SideConversationsCardProps> = ({
  ticketId,
  token,
  userRole,
}) => {
  const [conversations, setConversations] = useState<SideConversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // New conversation form state
  const [showNewModal, setShowNewModal] = useState(false);
  const [newKind, setNewKind] = useState<'supplier' | 'agency'>('supplier');
  const [newSubject, setNewSubject] = useState('');
  const [newRecKind, setNewRecKind] = useState<'external_email' | 'internal_user' | 'role_ref'>('external_email');
  const [newRecValue, setNewRecValue] = useState('');
  const [creatingConv, setCreatingConv] = useState(false);

  // Message composer state
  const [msgVisibility, setMsgVisibility] = useState<'internal' | 'external'>('internal');
  const [msgBody, setMsgBody] = useState('');
  const [sendingMsg, setSendingMsg] = useState(false);

  // Add recipient inline state
  const [showAddRec, setShowAddRec] = useState(false);
  const [addRecKind, setAddRecKind] = useState<'external_email' | 'internal_user' | 'role_ref'>('external_email');
  const [addRecValue, setAddRecValue] = useState('');
  const [addingRec, setAddingRec] = useState(false);

  // Outbox retry state
  const [retryingId, setRetryingId] = useState<string | null>(null);

  // Pre-send recipient check warnings (Phase 8B)
  const [recipientWarnings, setRecipientWarnings] = useState<{
    has_warnings: boolean;
    warnings: Array<{ recipient_id: string; value: string; kind: string; type: string; message: string }>;
  } | null>(null);

  useEffect(() => {
    if (!activeConvId) {
      setRecipientWarnings(null);
      return;
    }
    const checkRecipients = async () => {
      try {
        const res = await fetch(`/api/v1/conversations/${activeConvId}/recipients/check`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) {
          const data = await res.json();
          setRecipientWarnings(data);
        }
      } catch {
        // Non-blocking
      }
    };
    checkRecipients();
  }, [activeConvId, token]);

  const fetchConversations = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetch(`/api/v1/conversations/tickets/${ticketId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        throw new Error('Failed to load side conversations');
      }
      const data = await res.json();
      const list = Array.isArray(data) ? data : [];
      setConversations(list);
      if (list.length > 0 && !activeConvId) {
        setActiveConvId(list[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchConversations();
  }, [ticketId]);

  const safeConversations = Array.isArray(conversations) ? conversations : [];
  const activeConv = safeConversations.find((c) => c.id === activeConvId);

  const handleCreateConversation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSubject.trim()) return;

    try {
      setCreatingConv(true);
      setError(null);
      const recipients = [];
      if (newRecValue.trim()) {
        recipients.push({ kind: newRecKind, value: newRecValue.trim() });
      }

      const res = await fetch(`/api/v1/conversations/tickets/${ticketId}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          kind: newKind,
          subject: newSubject.trim(),
          recipients,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to create side conversation');
      }

      const created: SideConversation = await res.json();
      setConversations((prev) => [...prev, created]);
      setActiveConvId(created.id);
      setShowNewModal(false);
      setNewSubject('');
      setNewRecValue('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error creating conversation');
    } finally {
      setCreatingConv(false);
    }
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeConv || !msgBody.trim()) return;

    try {
      setSendingMsg(true);
      setError(null);
      const res = await fetch(`/api/v1/conversations/${activeConv.id}/messages`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          visibility: msgVisibility,
          body: msgBody.trim(),
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to send message');
      }

      setMsgBody('');
      await fetchConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error sending message');
    } finally {
      setSendingMsg(false);
    }
  };

  const handleAddRecipient = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeConv || !addRecValue.trim()) return;

    try {
      setAddingRec(true);
      setError(null);
      const res = await fetch(`/api/v1/conversations/${activeConv.id}/recipients`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          kind: addRecKind,
          value: addRecValue.trim(),
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to add recipient');
      }

      setShowAddRec(false);
      setAddRecValue('');
      await fetchConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error adding recipient');
    } finally {
      setAddingRec(false);
    }
  };

  const handleRemoveRecipient = async (recipientId: string) => {
    if (!activeConv) return;
    try {
      setError(null);
      const res = await fetch(
        `/api/v1/conversations/${activeConv.id}/recipients/${recipientId}`,
        {
          method: 'DELETE',
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      if (!res.ok) {
        throw new Error('Failed to remove recipient');
      }
      await fetchConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error removing recipient');
    }
  };

  const handleRetryOutbox = async (outboxId: string) => {
    try {
      setRetryingId(outboxId);
      setError(null);
      const res = await fetch(`/api/v1/conversations/outbox/${outboxId}/retry`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        throw new Error('Failed to retry outbox delivery');
      }
      await fetchConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error retrying outbox delivery');
    } finally {
      setRetryingId(null);
    }
  };

  if (loading && safeConversations.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow-sm border border-slate-200 p-6 flex items-center justify-center space-x-2">
        <RefreshCw className="w-5 h-5 text-indigo-600 animate-spin" />
        <span className="text-slate-600 text-sm">Loading side conversations...</span>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border border-slate-200 overflow-hidden" data-testid="side-conversations-card">
      {/* Header */}
      <div className="px-6 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <MessageSquare className="w-5 h-5 text-indigo-600" />
          <h3 className="font-semibold text-slate-800">Side Conversations & Threads</h3>
          <span className="text-xs bg-indigo-100 text-indigo-800 font-semibold px-2 py-0.5 rounded-full">
            {safeConversations.length}
          </span>
        </div>
        {userRole !== 'requester' && (
          <button
            onClick={() => setShowNewModal(true)}
            className="flex items-center space-x-1 px-3 py-1.5 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-md shadow-sm transition"
            data-testid="new-conversation-button"
          >
            <Plus className="w-4 h-4" />
            <span>New Thread</span>
          </button>
        )}
      </div>

      {error && (
        <div className="mx-6 mt-4 p-3 bg-red-50 border border-red-200 text-red-700 rounded-md text-sm flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-red-500 hover:text-red-700">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {safeConversations.length === 0 ? (
        <div className="p-8 text-center text-slate-500 text-sm">
          <MessageSquare className="w-10 h-10 text-slate-300 mx-auto mb-2" />
          <p className="font-medium text-slate-700">No side conversations yet</p>
          <p className="text-xs text-slate-400 mt-1">
            Create a supplier or agency thread with an explicit recipient list.
          </p>
        </div>
      ) : (
        <div className="flex flex-col lg:flex-row min-h-[420px]">
          {/* Thread List Sidebar */}
          <div className="w-full lg:w-72 border-r border-slate-200 bg-slate-50 p-3 space-y-1">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 px-2 py-1">
              Active Threads
            </div>
            {safeConversations.map((conv) => {
              const isSelected = conv.id === activeConvId;
              const failedOutboxCount = conv.outbox_items.filter((o) => o.status === 'failed').length;

              return (
                <button
                  key={conv.id}
                  onClick={() => setActiveConvId(conv.id)}
                  className={`w-full text-left p-3 rounded-lg text-sm transition flex flex-col space-y-1 ${
                    isSelected
                      ? 'bg-white shadow-sm border border-indigo-200 text-slate-900'
                      : 'hover:bg-slate-100 text-slate-700'
                  }`}
                  data-testid={`thread-tab-${conv.id}`}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={`text-xs px-1.5 py-0.5 rounded font-medium ${
                        conv.kind === 'supplier'
                          ? 'bg-amber-100 text-amber-800'
                          : 'bg-blue-100 text-blue-800'
                      }`}
                    >
                      {conv.kind.toUpperCase()}
                    </span>
                    {failedOutboxCount > 0 && (
                      <span className="flex items-center text-xs text-red-600 font-semibold space-x-1">
                        <AlertCircle className="w-3.5 h-3.5" />
                        <span>{failedOutboxCount} failed</span>
                      </span>
                    )}
                  </div>
                  <div className="font-semibold truncate">{conv.subject}</div>
                  <div className="text-xs text-slate-400 flex items-center justify-between">
                    <span>{conv.recipients.length} recipients</span>
                    <span>{conv.messages.length} msgs</span>
                  </div>
                </button>
              );
            })}
          </div>

          {/* Thread Conversation Pane */}
          {activeConv && (
            <div className="flex-1 flex flex-col bg-white">
              {/* Thread Info & Recipients Bar */}
              <div className="p-4 border-b border-slate-200 bg-slate-50/50 space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="font-bold text-slate-800 text-base">{activeConv.subject}</h4>
                    <p className="text-xs text-slate-500">
                      Started by {activeConv.creator_name || 'System'} •{' '}
                      {new Date(activeConv.created_at).toLocaleString()}
                    </p>
                  </div>
                  <span
                    className={`text-xs px-2.5 py-1 rounded-full font-semibold ${
                      activeConv.kind === 'supplier'
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-blue-100 text-blue-800'
                    }`}
                  >
                    {activeConv.kind === 'supplier' ? 'Supplier Thread' : 'Agency Thread'}
                  </span>
                </div>

                {/* Explicit Recipient List (OT09) */}
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                      Explicit Recipients (Survives Transfers):
                    </span>
                    {userRole !== 'requester' && (
                      <button
                        onClick={() => setShowAddRec(!showAddRec)}
                        className="text-xs text-indigo-600 hover:text-indigo-800 font-medium flex items-center space-x-1"
                        data-testid="add-recipient-toggle"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        <span>Add Recipient</span>
                      </button>
                    )}
                  </div>

                  <div className="flex flex-wrap gap-2">
                    {activeConv.recipients.map((r) => {
                      return (
                        <div
                          key={r.id}
                          className={`inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
                            r.kind === 'role_ref'
                              ? 'bg-purple-50 border-purple-200 text-purple-800'
                              : r.kind === 'internal_user'
                              ? 'bg-slate-100 border-slate-200 text-slate-700'
                              : 'bg-blue-50 border-blue-200 text-blue-800'
                          }`}
                          data-testid={`recipient-chip-${r.id}`}
                        >
                          {r.kind === 'role_ref' && <Shield className="w-3 h-3 text-purple-600" />}
                          {r.kind === 'internal_user' && <User className="w-3 h-3 text-slate-500" />}
                          {r.kind === 'external_email' && <Globe className="w-3 h-3 text-blue-600" />}
                          <span>{r.display_name || r.value}</span>
                          {userRole !== 'requester' && (
                            <button
                              onClick={() => handleRemoveRecipient(r.id)}
                              className="text-slate-400 hover:text-red-600 ml-1"
                              title="Remove recipient"
                            >
                              <X className="w-3 h-3" />
                            </button>
                          )}
                        </div>
                      );
                    })}
                  </div>

                  {/* Add Recipient Form */}
                  {showAddRec && (
                    <form onSubmit={handleAddRecipient} className="pt-2 flex items-center space-x-2">
                      <select
                        value={addRecKind}
                        onChange={(e) => setAddRecKind(e.target.value as any)}
                        className="text-xs border border-slate-300 rounded px-2 py-1 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                      >
                        <option value="external_email">External Email</option>
                        <option value="role_ref">Role Ref (ticket_owner)</option>
                        <option value="internal_user">Internal User</option>
                      </select>
                      <input
                        type="text"
                        placeholder={
                          addRecKind === 'role_ref'
                            ? 'ticket_owner'
                            : addRecKind === 'external_email'
                            ? 'e.g. partner@supplier.com'
                            : 'User ID or Email'
                        }
                        value={addRecValue}
                        onChange={(e) => setAddRecValue(e.target.value)}
                        className="text-xs border border-slate-300 rounded px-2 py-1 flex-1 text-slate-800 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                      />
                      <button
                        type="submit"
                        disabled={addingRec || !addRecValue.trim()}
                        className="px-3 py-1 bg-indigo-600 text-white rounded text-xs font-semibold hover:bg-indigo-700 disabled:opacity-50 transition"
                      >
                        {addingRec ? 'Adding...' : 'Add'}
                      </button>
                      <button
                        type="button"
                        onClick={() => setShowAddRec(false)}
                        className="text-slate-400 hover:text-slate-600 text-xs"
                      >
                        Cancel
                      </button>
                    </form>
                  )}
                </div>
              </div>

              {/* Messages Flow */}
              <div className="flex-1 p-4 overflow-y-auto space-y-3 max-h-[350px]">
                {activeConv.messages.length === 0 ? (
                  <div className="text-center py-8 text-slate-400 text-xs">
                    No messages yet. Send an internal note or external reply below.
                  </div>
                ) : (
                  activeConv.messages.map((m) => {
                    const isInternal = m.visibility === 'internal';

                    return (
                      <div
                        key={m.id}
                        className={`rounded-lg p-3 text-sm border ${
                          isInternal
                            ? 'bg-amber-50/70 border-amber-200 text-amber-900'
                            : 'bg-blue-50/70 border-blue-200 text-blue-950'
                        }`}
                        data-testid={`message-${m.id}`}
                      >
                        <div className="flex items-center justify-between mb-1.5">
                          <div className="flex items-center space-x-1.5">
                            {isInternal ? (
                              <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-xs font-bold bg-amber-200/70 text-amber-900">
                                <Lock className="w-3 h-3" />
                                <span>INTERNAL NOTE</span>
                              </span>
                            ) : (
                              <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-xs font-bold bg-blue-200/70 text-blue-900">
                                <Send className="w-3 h-3" />
                                <span>EXTERNAL REPLY</span>
                              </span>
                            )}
                            <span className="font-semibold text-xs text-slate-700">
                              {m.author_name || 'Agent'}
                            </span>
                          </div>
                          <span className="text-xs text-slate-400">
                            {new Date(m.created_at).toLocaleTimeString([], {
                              hour: '2-digit',
                              minute: '2-digit',
                            })}
                          </span>
                        </div>
                        <p className="whitespace-pre-wrap text-sm leading-relaxed">{m.body}</p>
                      </div>
                    );
                  })
                )}
              </div>

              {/* Outbox Status Tray (OT11 / Outbox) */}
              {activeConv.outbox_items.length > 0 && (
                <div className="border-t border-slate-200 bg-slate-50 px-4 py-2.5">
                  <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5 flex items-center space-x-1">
                    <Mail className="w-3.5 h-3.5 text-slate-400" />
                    <span>Outbox Delivery Track ({activeConv.outbox_items.length})</span>
                  </div>
                  <div className="space-y-1.5 max-h-28 overflow-y-auto">
                    {activeConv.outbox_items.map((ob) => (
                      <div
                        key={ob.id}
                        className="flex items-center justify-between text-xs bg-white border border-slate-200 rounded px-2.5 py-1"
                        data-testid={`outbox-item-${ob.id}`}
                      >
                        <div className="flex items-center space-x-2 truncate">
                          {ob.status === 'delivered' && (
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 flex-shrink-0" />
                          )}
                          {ob.status === 'queued' && (
                            <Clock className="w-3.5 h-3.5 text-amber-600 flex-shrink-0" />
                          )}
                          {ob.status === 'failed' && (
                            <AlertCircle className="w-3.5 h-3.5 text-red-600 flex-shrink-0" />
                          )}
                          <span className="font-medium text-slate-700 truncate">{ob.recipient}</span>
                          <span className="text-slate-400">({ob.attempts} attempt)</span>
                        </div>
                        <div className="flex items-center space-x-2 flex-shrink-0 ml-2">
                          <StatusBadge status={ob.status} />
                          {ob.status === 'failed' && userRole !== 'requester' && (
                            <button
                              onClick={() => handleRetryOutbox(ob.id)}
                              disabled={retryingId === ob.id}
                              className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 disabled:opacity-50 underline ml-1"
                              data-testid={`retry-outbox-${ob.id}`}
                            >
                              {retryingId === ob.id ? 'Retrying...' : 'Retry'}
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Pre-Send Recipient Warning Banner (Phase 8B) */}
              {recipientWarnings?.has_warnings && (
                <div className="mx-3 mt-2 p-2.5 rounded-lg bg-amber-50 border border-amber-300 text-amber-900 text-xs">
                  <div className="flex items-center space-x-1 font-bold text-amber-800 uppercase tracking-wider text-[11px] mb-1">
                    <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
                    <span>Pre-Send Recipient Warnings (Phase 8B)</span>
                  </div>
                  <ul className="list-disc list-inside space-y-0.5 text-amber-800 text-[11px]">
                    {recipientWarnings.warnings.map((w, idx) => (
                      <li key={idx}>
                        <span className="font-semibold">{w.value}</span>: {w.message}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Message Composer (OT11) */}
              {userRole !== 'requester' && (
                <form onSubmit={handleSendMessage} className="p-3 border-t border-slate-200 bg-white space-y-2">
                  <div className="flex items-center space-x-2">
                    <button
                      type="button"
                      onClick={() => setMsgVisibility('internal')}
                      className={`flex items-center space-x-1.5 px-3 py-1 rounded-md text-xs font-semibold transition ${
                        msgVisibility === 'internal'
                          ? 'bg-amber-100 text-amber-900 border border-amber-300 shadow-sm'
                          : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                      }`}
                      data-testid="select-internal-note"
                    >
                      <Lock className="w-3.5 h-3.5" />
                      <span>Internal Note</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => setMsgVisibility('external')}
                      className={`flex items-center space-x-1.5 px-3 py-1 rounded-md text-xs font-semibold transition ${
                        msgVisibility === 'external'
                          ? 'bg-blue-100 text-blue-900 border border-blue-300 shadow-sm'
                          : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                      }`}
                      data-testid="select-external-reply"
                    >
                      <Send className="w-3.5 h-3.5" />
                      <span>External Reply</span>
                    </button>
                    <span className="text-xs text-slate-400 italic">
                      {msgVisibility === 'internal'
                        ? 'Never sent to outbox or external recipients.'
                        : 'Dispatched via outbox to all active recipients.'}
                    </span>
                  </div>

                  <div className="flex items-end space-x-2">
                    <textarea
                      value={msgBody}
                      onChange={(e) => setMsgBody(e.target.value)}
                      placeholder={
                        msgVisibility === 'internal'
                          ? 'Write an internal note for agents and managers...'
                          : 'Write an external reply dispatched to the thread recipients...'
                      }
                      rows={2}
                      className="flex-1 text-sm border border-slate-300 rounded-md p-2 text-slate-800 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                      data-testid="message-body-input"
                    />
                    <button
                      type="submit"
                      disabled={sendingMsg || !msgBody.trim()}
                      className={`px-4 py-2 rounded-md text-xs font-bold text-white shadow-sm flex items-center space-x-1 transition disabled:opacity-50 ${
                        msgVisibility === 'internal'
                          ? 'bg-amber-600 hover:bg-amber-700'
                          : 'bg-indigo-600 hover:bg-indigo-700'
                      }`}
                      data-testid="send-message-button"
                    >
                      <Send className="w-3.5 h-3.5" />
                      <span>{sendingMsg ? 'Sending...' : 'Send'}</span>
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}
        </div>
      )}

      {/* New Thread Modal */}
      {showNewModal && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl border border-slate-200 max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-slate-800 text-base flex items-center space-x-2">
                <MessageSquare className="w-5 h-5 text-indigo-600" />
                <span>Start New Side Conversation</span>
              </h3>
              <button
                onClick={() => setShowNewModal(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateConversation} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Conversation Kind
                </label>
                <div className="flex space-x-4">
                  <label className="flex items-center space-x-2 text-xs text-slate-700">
                    <input
                      type="radio"
                      name="convKind"
                      checked={newKind === 'supplier'}
                      onChange={() => setNewKind('supplier')}
                      className="text-indigo-600"
                    />
                    <span>Supplier Thread</span>
                  </label>
                  <label className="flex items-center space-x-2 text-xs text-slate-700">
                    <input
                      type="radio"
                      name="convKind"
                      checked={newKind === 'agency'}
                      onChange={() => setNewKind('agency')}
                      className="text-indigo-600"
                    />
                    <span>Agency Thread</span>
                  </label>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Subject</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Hotel reservation verification with Hilton"
                  value={newSubject}
                  onChange={(e) => setNewSubject(e.target.value)}
                  className="w-full text-sm border border-slate-300 rounded px-3 py-1.5 text-slate-800 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                />
              </div>

              <div className="border-t pt-3">
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Initial Recipient (Optional)
                </label>
                <div className="flex space-x-2 mb-2">
                  <select
                    value={newRecKind}
                    onChange={(e) => setNewRecKind(e.target.value as any)}
                    className="text-xs border border-slate-300 rounded px-2 py-1 bg-white text-slate-800"
                  >
                    <option value="external_email">External Email</option>
                    <option value="role_ref">Role Ref (ticket_owner)</option>
                    <option value="internal_user">Internal User</option>
                  </select>
                  <input
                    type="text"
                    placeholder={
                      newRecKind === 'role_ref'
                        ? 'ticket_owner'
                        : newRecKind === 'external_email'
                        ? 'e.g. partner@supplier.com'
                        : 'User ID or Email'
                    }
                    value={newRecValue}
                    onChange={(e) => setNewRecValue(e.target.value)}
                    className="text-xs border border-slate-300 rounded px-2 py-1 flex-1 text-slate-800"
                  />
                </div>
                <p className="text-xs text-slate-400">
                  You can add more recipients to this thread after creation.
                </p>
              </div>

              <div className="flex justify-end space-x-2 pt-2 border-t">
                <button
                  type="button"
                  onClick={() => setShowNewModal(false)}
                  className="px-3 py-1.5 text-xs text-slate-600 hover:text-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creatingConv || !newSubject.trim()}
                  className="px-4 py-1.5 text-xs font-bold text-white bg-indigo-600 hover:bg-indigo-700 rounded disabled:opacity-50 transition"
                  data-testid="create-thread-submit"
                >
                  {creatingConv ? 'Creating...' : 'Create Thread'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
