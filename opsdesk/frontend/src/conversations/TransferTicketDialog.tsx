import React, { useState, useEffect } from 'react';
import {
  ArrowRight,
  Shield,
  User,
  Globe,
  AlertCircle,
  CheckCircle2,
  X,
  FileCheck,
} from 'lucide-react';

export interface TransferReviewItem {
  conversation_id: string;
  conversation_subject: string;
  before_recipients: Array<{
    id: string;
    kind: string;
    value: string;
    resolved_value?: string;
    display_name?: string;
  }>;
  after_recipients: Array<{
    id: string;
    kind: string;
    value: string;
    resolved_value?: string;
    display_name?: string;
    note?: string;
  }>;
  notes: string[];
}

export interface TicketTransferResponse {
  ticket_id: string;
  previous_owner_id?: string | null;
  previous_owner_name?: string | null;
  new_owner_id: string;
  new_owner_name: string;
  note?: string | null;
  reviews: TransferReviewItem[];
}

interface TransferTicketDialogProps {
  ticketId: string;
  currentOwnerName?: string | null;
  token: string;
  onClose: () => void;
  onTransferred: () => void;
}

export const TransferTicketDialog: React.FC<TransferTicketDialogProps> = ({
  ticketId,
  currentOwnerName,
  token,
  onClose,
  onTransferred,
}) => {
  const [agents, setAgents] = useState<Array<{ id: string; name: string; role: string; regions: string[] }>>([]);
  const [selectedAgentId, setSelectedAgentId] = useState('');
  const [transferNote, setTransferNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Transfer review result
  const [reviewResult, setReviewResult] = useState<TicketTransferResponse | null>(null);

  useEffect(() => {
    // Fetch available agents for reassignment
    const fetchAgents = async () => {
      try {
        const res = await fetch('/api/v1/users', {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) {
          const data = await res.json();
          const eligible = data.filter((u: any) =>
            ['agent', 'lead', 'admin', 'escalation_manager'].includes(u.role)
          );
          setAgents(eligible);
          if (eligible.length > 0) {
            setSelectedAgentId(eligible[0].id);
          }
        }
      } catch (err) {
        console.error('Failed to load agents list', err);
      }
    };
    fetchAgents();
  }, [token]);

  const handleTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedAgentId) return;

    try {
      setLoading(true);
      setError(null);

      const res = await fetch(`/api/v1/tickets/${ticketId}/transfer`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          new_owner_id: selectedAgentId,
          note: transferNote.trim() || undefined,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to transfer ticket');
      }

      const data: TicketTransferResponse = await res.json();
      setReviewResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error transferring ticket');
    } finally {
      setLoading(false);
    }
  };

  const handleComplete = () => {
    onTransferred();
    onClose();
  };

  return (
    <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center z-50 p-4" data-testid="transfer-ticket-dialog">
      <div className="bg-white rounded-xl shadow-2xl border border-slate-200 max-w-xl w-full p-6 space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between border-b pb-3">
          <div className="flex items-center space-x-2">
            <ArrowRight className="w-5 h-5 text-indigo-600" />
            <h3 className="font-bold text-slate-900 text-lg">
              {reviewResult ? 'Transfer & Recipient Review (OT10)' : 'Transfer Ticket Ownership'}
            </h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
            <X className="w-5 h-5" />
          </button>
        </div>

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 rounded-md text-sm flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {!reviewResult ? (
          /* Transfer Form */
          <form onSubmit={handleTransfer} className="space-y-4">
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-md text-xs text-slate-600 space-y-1">
              <p className="font-semibold text-slate-800">
                Current Owner: {currentOwnerName || 'Unassigned'}
              </p>
              <p className="text-slate-500">
                Transferring this ticket triggers an automatic recipient re-check across all active
                side conversations. Role-bound recipients (<code className="text-indigo-600">ticket_owner</code>)
                will automatically point to the new owner, while external supplier emails remain unchanged.
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Select New Owner
              </label>
              <select
                value={selectedAgentId}
                onChange={(e) => setSelectedAgentId(e.target.value)}
                className="w-full text-sm border border-slate-300 rounded-md px-3 py-2 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                data-testid="transfer-agent-select"
              >
                {agents.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name} ({a.role} • {a.regions.join(', ') || 'Global'})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Handover Note (Optional)
              </label>
              <textarea
                value={transferNote}
                onChange={(e) => setTransferNote(e.target.value)}
                placeholder="e.g. Handing over flight cancellation inquiry to regional APAC desk..."
                rows={3}
                className="w-full text-sm border border-slate-300 rounded-md p-2.5 text-slate-800 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                data-testid="transfer-note-input"
              />
            </div>

            <div className="flex justify-end space-x-2 pt-2 border-t">
              <button
                type="button"
                onClick={onClose}
                className="px-3.5 py-1.5 text-xs text-slate-600 hover:text-slate-800 font-medium"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading || !selectedAgentId}
                className="px-4 py-2 text-xs font-bold text-white bg-indigo-600 hover:bg-indigo-700 rounded-md shadow-sm disabled:opacity-50 transition"
                data-testid="transfer-confirm-submit"
              >
                {loading ? 'Evaluating Transfer...' : 'Transfer & Review Recipients'}
              </button>
            </div>
          </form>
        ) : (
          /* Transfer Review Display (OT10 Review Dialog) */
          <div className="space-y-4" data-testid="transfer-review-summary">
            <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-md text-xs text-emerald-800 flex items-center space-x-2">
              <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
              <div>
                <p className="font-bold">
                  Transferred from {reviewResult.previous_owner_name || 'Unassigned'} to {reviewResult.new_owner_name}
                </p>
                <p className="text-emerald-700">
                  Recipient review saved. Thread participants have been audited.
                </p>
              </div>
            </div>

            {reviewResult.reviews.length === 0 ? (
              <div className="p-4 text-center text-xs text-slate-500 bg-slate-50 rounded-md">
                No active side conversations on this ticket. Ownership updated directly.
              </div>
            ) : (
              <div className="space-y-3 max-h-72 overflow-y-auto">
                {reviewResult.reviews.map((rev) => (
                  <div
                    key={rev.conversation_id}
                    className="p-3 bg-slate-50 border border-slate-200 rounded-lg text-xs space-y-2"
                  >
                    <div className="font-bold text-slate-800 flex items-center justify-between">
                      <span className="flex items-center space-x-1.5">
                        <FileCheck className="w-4 h-4 text-indigo-600" />
                        <span>{rev.conversation_subject}</span>
                      </span>
                      <span className="text-slate-400 font-normal">
                        {rev.after_recipients.length} recipients
                      </span>
                    </div>

                    <div className="space-y-1">
                      {rev.after_recipients.map((rec) => (
                        <div
                          key={rec.id}
                          className="flex items-center justify-between bg-white border border-slate-200 rounded p-1.5"
                        >
                          <div className="flex items-center space-x-1.5 truncate">
                            {rec.kind === 'role_ref' && (
                              <Shield className="w-3.5 h-3.5 text-purple-600 flex-shrink-0" />
                            )}
                            {rec.kind === 'internal_user' && (
                              <User className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />
                            )}
                            {rec.kind === 'external_email' && (
                              <Globe className="w-3.5 h-3.5 text-blue-600 flex-shrink-0" />
                            )}
                            <span className="font-semibold text-slate-700">{rec.display_name}</span>
                          </div>
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              rec.kind === 'role_ref'
                                ? 'bg-purple-100 text-purple-800'
                                : 'bg-slate-100 text-slate-600'
                            }`}
                          >
                            {rec.note || 'Unchanged'}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="flex justify-end pt-2 border-t">
              <button
                type="button"
                onClick={handleComplete}
                className="px-4 py-2 text-xs font-bold text-white bg-indigo-600 hover:bg-indigo-700 rounded-md shadow-sm transition"
                data-testid="transfer-review-done"
              >
                Done
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
