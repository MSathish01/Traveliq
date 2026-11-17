import React, { useState, useEffect } from 'react';
import { AlertTriangle, ShieldAlert, X } from 'lucide-react';

interface EscalateTicketDialogProps {
  ticketId: string;
  ticketRef: string;
  token: string;
  onClose: () => void;
  onEscalated: () => void;
}

const REASON_CODES = [
  { code: 'CHECKIN_IMMINENT', label: 'Check-in Imminent (Guest at hotel or <24h)' },
  { code: 'VIP_GUEST', label: 'VIP or High-Value Booking Escalation' },
  { code: 'SUPPLIER_UNRESPONSIVE', label: 'Supplier Silent / Unresponsive to Inquiries' },
  { code: 'SLA_BREACH_RISK', label: 'SLA Breach Risk (Requires Senior Intervention)' },
  { code: 'REPEATED_COMPLAINT', label: 'Repeated Complaints on Same TBOH' },
];

export const EscalateTicketDialog: React.FC<EscalateTicketDialogProps> = ({
  ticketId,
  ticketRef,
  token,
  onClose,
  onEscalated,
}) => {
  const [reasonCode, setReasonCode] = useState(REASON_CODES[0].code);
  const [note, setNote] = useState('');
  const [managers, setManagers] = useState<Array<{ id: string; name: string; role: string }>>([]);
  const [selectedManagerId, setSelectedManagerId] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Fetch escalation managers
    const fetchManagers = async () => {
      try {
        const res = await fetch('/api/v1/users', {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) {
          const data = await res.json();
          const ems = data.filter((u: any) =>
            ['escalation_manager', 'lead', 'admin'].includes(u.role)
          );
          setManagers(ems);
        }
      } catch (err) {
        console.error('Error fetching managers', err);
      }
    };
    fetchManagers();
  }, [token]);

  const handleEscalate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reasonCode || !note.trim()) return;

    try {
      setLoading(true);
      setError(null);

      const res = await fetch(`/api/v1/tickets/${ticketId}/escalate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          reason_code: reasonCode,
          note: note.trim(),
          manager_id: selectedManagerId || undefined,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Failed to escalate ticket');
      }

      onEscalated();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error escalating ticket');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center z-50 p-4"
      data-testid="escalate-ticket-dialog"
    >
      <div className="bg-white rounded-xl shadow-2xl border border-slate-200 max-w-lg w-full p-6 space-y-4">
        {/* Header */}
        <div className="flex items-center justify-between border-b pb-3">
          <div className="flex items-center space-x-2 text-rose-600">
            <ShieldAlert className="w-5 h-5" />
            <h3 className="font-bold text-slate-900 text-lg">
              Escalate Ticket {ticketRef}
            </h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
            <X className="w-5 h-5" />
          </button>
        </div>

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 rounded-md text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleEscalate} className="space-y-4">
          <div className="p-3 bg-rose-50/70 border border-rose-200 rounded-md text-xs text-rose-900 flex items-start space-x-2">
            <AlertTriangle className="w-4 h-4 text-rose-600 flex-shrink-0 mt-0.5" />
            <p>
              Escalation places this ticket in the senior manager queue, changes status to{' '}
              <strong>Escalated</strong>, and alerts the regional Escalation Desk. A valid reason
              code and operational note are required.
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Escalation Reason Code *
            </label>
            <select
              value={reasonCode}
              onChange={(e) => setReasonCode(e.target.value)}
              className="w-full text-sm border border-slate-300 rounded-md px-3 py-2 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-rose-500 font-medium"
              data-testid="escalation-reason-select"
            >
              {REASON_CODES.map((r) => (
                <option key={r.code} value={r.code}>
                  {r.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Operational Note (Required) *
            </label>
            <textarea
              required
              rows={3}
              placeholder="Explain the operational reason, supplier state, or guest emergency requiring senior manager intervention..."
              value={note}
              onChange={(e) => setNote(e.target.value)}
              className="w-full text-sm border border-slate-300 rounded-md p-2.5 text-slate-800 focus:outline-none focus:ring-1 focus:ring-rose-500"
              data-testid="escalation-note-input"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Assign to Specific Manager (Optional)
            </label>
            <select
              value={selectedManagerId}
              onChange={(e) => setSelectedManagerId(e.target.value)}
              className="w-full text-sm border border-slate-300 rounded-md px-3 py-2 bg-white text-slate-800 focus:outline-none focus:ring-1 focus:ring-indigo-500 text-xs"
            >
              <option value="">Auto-Assign Regional Escalation Manager (Least Loaded)</option>
              {managers.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name} ({m.role})
                </option>
              ))}
            </select>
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
              disabled={loading || !note.trim()}
              className="px-4 py-2 text-xs font-bold text-white bg-rose-600 hover:bg-rose-700 rounded-md shadow-sm disabled:opacity-50 transition"
              data-testid="confirm-escalation-button"
            >
              {loading ? 'Escalating...' : 'Escalate Ticket'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
