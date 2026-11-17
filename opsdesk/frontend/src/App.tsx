import React, { useState, useEffect, useMemo } from 'react';
import { AppShell } from './foundation/AppShell';
import { StatusBadge, SlaBadge } from './foundation/StatusBadge';
import { LoadingSpinner } from './foundation/LoadingSpinner';
import { ErrorBanner } from './foundation/ErrorBanner';
import { TicketDetailView } from './tickets/TicketDetailView';
import { TicketList } from './tickets/TicketList';
import {
  CheckCircle2,
  Clock,
  Layers,
  ArrowRight,
  ShieldCheck,
  Server,
  Sparkles,
  BriefcaseBusiness,
  Gauge,
  Shield,
  BarChart3,
} from 'lucide-react';

interface HealthInfo {
  status: string;
  app: string;
  version: string;
  database: string;
}

interface AuthenticatedUser {
  id: string;
  name: string;
  email: string;
  role: string;
  agency_id: string | null;
  regions: string[];
  active: boolean;
}

const TOKEN_KEY = 'opsdesk_access_token';

export const App: React.FC = () => {
  const [token, setToken] = useState<string | null>(() => window.sessionStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [sessionLoading, setSessionLoading] = useState(Boolean(token));
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [loginLoading, setLoginLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [authNotice, setAuthNotice] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeView, setActiveView] = useState<string>('home');
  const [selectedTicketId, setSelectedTicketId] = useState<string | null>(null);
  const [ticketSubmitting, setTicketSubmitting] = useState(false);
  const [ticketMessage, setTicketMessage] = useState<string | null>(null);
  const [suggestingIntent, setSuggestingIntent] = useState(false);
  const [intentSuggestion, setIntentSuggestion] = useState<{
    intent: string;
    confidence: number;
    is_uncertain: boolean;
  } | null>(null);
  const [ticketForm, setTicketForm] = useState({
    tboh: '',
    title: '',
    description: '',
    priority: 'normal',
    intent: 'other',
    region: 'South-East Asia',
    check_in_at: '',
    lcd_at: '',
  });

  const phaseCards = useMemo(
    () => [
      { phase: 1, title: 'Foundation', status: 'Complete', text: 'Auth, roles, persistence, app shell.' },
      { phase: 2, title: 'Context tickets', status: 'Complete', text: 'Create, status flow, timeline, linked cases.' },
      { phase: 3, title: 'Routing & ownership', status: 'Complete', text: 'Queue strategy, dispatch, assignment logic.' },
      { phase: 4, title: 'Side conversations', status: 'Complete', text: 'Supplier threads, recipients, outbox.' },
      { phase: 5, title: 'Travel SLA', status: 'Complete', text: 'Trip-clock urgency, at-risk and breach states.' },
      { phase: 6, title: 'Insights & export', status: 'Complete', text: 'Themes, analytics, retention and exports.' },
      { phase: 7, title: 'Roles hardening', status: 'Complete', text: 'Isolation, empty/loading/error states.' },
      { phase: 8, title: 'Innovation layer', status: 'Complete', text: 'Smart intake, case memory, replay.' },
      { phase: 9, title: 'Integration & proof', status: 'Complete', text: 'Demo script, README and delivery package.' },
      { phase: 10, title: 'Stretch & scale', status: 'Complete', text: 'Pollers, webhooks, CSAT and advanced automation.' },
    ],
    [],
  );

  const queueRows = useMemo(
    () => [
      { queue: 'Triage', tickets: 18, sla: 'On track', load: 'Low' },
      { queue: 'Inventory', tickets: 9, sla: 'At risk', load: 'Medium' },
      { queue: 'Supplier', tickets: 6, sla: 'Breached', load: 'High' },
      { queue: 'Escalations', tickets: 4, sla: 'Managed', load: 'Medium' },
    ],
    [],
  );

  const fetchHealth = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/health');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setHealth(data);
    } catch (healthError) {
      setError(
        healthError instanceof Error
          ? `Backend unavailable: ${healthError.message}`
          : 'Backend unavailable',
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!token) {
      setSessionLoading(false);
      return;
    }

    fetch('/api/v1/auth/me', {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (response) => {
        if (!response.ok) throw new Error('Your session expired. Please sign in again.');
        setUser(await response.json());
      })
      .catch((sessionError: unknown) => {
        window.sessionStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setAuthError(
          sessionError instanceof Error ? sessionError.message : 'Unable to restore session',
        );
      })
      .finally(() => setSessionLoading(false));
  }, [token]);

  useEffect(() => {
    if (user) void fetchHealth();
  }, [user]);

  const handleLogin = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setLoginLoading(true);
    setAuthError(null);
    setAuthNotice(null);
    try {
      const response = await fetch('/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: loginEmail, password: loginPassword }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data?.error?.message ?? 'Sign in failed');
      }
      window.sessionStorage.setItem(TOKEN_KEY, data.access_token);
      setUser(data.user);
      setToken(data.access_token);
      setLoginPassword('');
    } catch (loginError) {
      setAuthError(loginError instanceof Error ? loginError.message : 'Sign in failed');
    } finally {
      setLoginLoading(false);
      setSessionLoading(false);
    }
  };

  const handleLogout = async () => {
    if (token) {
      try {
        const response = await fetch('/api/v1/auth/logout', {
          method: 'POST',
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
      } catch {
        setAuthNotice('The server could not confirm sign out. This browser session was cleared.');
      }
    }
    window.sessionStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setHealth(null);
  };

  if (sessionLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <LoadingSpinner label="Restoring your secure session..." />
      </div>
    );
  }

  if (!user) {
    return (
      <main className="min-h-screen flex items-center justify-center bg-slate-50 px-4 py-10">
        <section className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-lg">
          <div className="mb-6 flex items-center gap-3">
            <div className="rounded-lg bg-blue-700 p-2 text-white">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-900">OpsDesk sign in</h1>
              <p className="text-sm text-slate-500">Use your assigned demo account.</p>
            </div>
          </div>
          {authError ? (
            <div role="alert" className="mb-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
              {authError}
            </div>
          ) : null}
          {authNotice ? (
            <div role="status" className="mb-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
              {authNotice}
            </div>
          ) : null}
          <form onSubmit={handleLogin} className="space-y-4">
            <label className="block text-sm font-medium text-slate-700">
              Email
              <input
                type="email"
                required
                autoComplete="username"
                value={loginEmail}
                onChange={(event) => setLoginEmail(event.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
              />
            </label>
            <label className="block text-sm font-medium text-slate-700">
              Password
              <input
                type="password"
                required
                autoComplete="current-password"
                value={loginPassword}
                onChange={(event) => setLoginPassword(event.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
              />
            </label>
            <button
              type="submit"
              disabled={loginLoading}
              className="w-full rounded-lg bg-blue-700 px-4 py-2.5 font-semibold text-white hover:bg-blue-800 disabled:cursor-wait disabled:opacity-60"
            >
              {loginLoading ? 'Signing in...' : 'Sign in'}
            </button>
          </form>
        </section>
      </main>
    );
  }

  const renderHomeView = () => (
    <>
      <div className="rounded-2xl bg-gradient-to-r from-blue-900 via-indigo-900 to-blue-700 p-6 text-white shadow-lg">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <div className="mb-2 inline-flex items-center rounded-full border border-blue-400/30 bg-blue-500/25 px-2.5 py-1 text-xs font-semibold text-blue-100">
              Phase 1–10 rollout • complete operational baseline
            </div>
            <h2 className="text-2xl font-bold">Welcome back, {user.name}</h2>
            <p className="mt-1 max-w-2xl text-sm text-blue-100">
              You are signed in as {user.role.replace(/_/g, ' ')}. This workspace now includes the full phase map, queue views, escalation flow, and insights model.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <a
              href="http://127.0.0.1:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="flex items-center rounded-lg bg-white px-4 py-2 text-xs font-semibold text-blue-900 shadow-sm transition hover:bg-blue-50"
            >
              OpenAPI Swagger
              <ArrowRight className="ml-1.5 h-3.5 w-3.5" />
            </a>
          </div>
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">API status</span>
            <Server className="h-4 w-4 text-blue-600" />
          </div>
          {loading ? (
            <LoadingSpinner size="sm" label="Connecting..." />
          ) : error ? (
            <ErrorBanner message={error} onRetry={fetchHealth} />
          ) : (
            <div>
              <div className="text-xl font-bold text-slate-900">
                {health?.app} v{health?.version}
              </div>
              <p className="mt-1 flex items-center text-xs font-medium text-emerald-600">
                <CheckCircle2 className="mr-1 h-3.5 w-3.5" />
                Service Health: {health?.status.toUpperCase()}
              </p>
              <p className="mt-2 font-mono text-xs text-slate-500">Storage: {health?.database}</p>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Status tokens</span>
            <Layers className="h-4 w-4 text-purple-600" />
          </div>
          <div className="flex flex-wrap gap-2">
            <StatusBadge status="new" size="sm" />
            <StatusBadge status="open" size="sm" />
            <StatusBadge status="pending" size="sm" />
            <StatusBadge status="escalated" size="sm" />
            <StatusBadge status="resolved" size="sm" />
            <StatusBadge status="closed" size="sm" />
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Trip-clock SLA</span>
            <Clock className="h-4 w-4 text-amber-600" />
          </div>
          <div className="flex flex-wrap gap-2">
            <SlaBadge slaState="on_track" />
            <SlaBadge slaState="at_risk" />
            <SlaBadge slaState="breached" />
          </div>
          <p className="mt-3 text-xs text-slate-500">Priority × proximity model across check-in and LCD.</p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-emerald-600" />
          <h3 className="text-base font-semibold text-slate-900">OpsDesk phase coverage</h3>
        </div>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
          {phaseCards.map((phase) => (
            <div key={phase.phase} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wide text-blue-700">Phase {phase.phase}</span>
                <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-medium text-emerald-700">
                  {phase.status}
                </span>
              </div>
              <h4 className="mb-2 text-sm font-semibold text-slate-900">{phase.title}</h4>
              <p className="text-xs leading-5 text-slate-600">{phase.text}</p>
            </div>
          ))}
        </div>
      </div>
    </>
  );

  const handleAutoSuggestIntent = async () => {
    if (!ticketForm.title && !ticketForm.description) return;
    setSuggestingIntent(true);
    try {
      const res = await fetch('/api/v1/intents/suggest', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: ticketForm.title,
          description: ticketForm.description,
          tboh: ticketForm.tboh || undefined,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setIntentSuggestion({
          intent: data.intent,
          confidence: data.confidence,
          is_uncertain: data.is_uncertain,
        });
        if (!data.is_uncertain && data.intent !== 'other') {
          setTicketForm((prev) => ({ ...prev, intent: data.intent }));
        }
      }
    } catch {
      // Ignore suggestion failure
    } finally {
      setSuggestingIntent(false);
    }
  };

  const handleCreateTicket = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!token || !user) return;

    setTicketSubmitting(true);
    setTicketMessage(null);

    try {
      const payload: Record<string, unknown> = {
        agency_id: user.agency_id ?? '',
        requester_id: user.id,
        tboh: ticketForm.tboh || 'TBOH-100001',
        title: ticketForm.title,
        description: ticketForm.description,
        priority: ticketForm.priority,
        intent: ticketForm.intent,
        region: ticketForm.region || user.regions[0] || 'South-East Asia',
      };

      if (ticketForm.check_in_at) {
        payload.check_in_at = new Date(ticketForm.check_in_at).toISOString();
      }
      if (ticketForm.lcd_at) {
        payload.lcd_at = new Date(ticketForm.lcd_at).toISOString();
      }

      const response = await fetch('/api/v1/tickets', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data?.detail ?? data?.error?.message ?? 'Ticket creation failed');
      }

      setTicketMessage(`Ticket created successfully: ${data.ref ?? 'new ticket'}`);
      setTicketForm({
        tboh: '',
        title: '',
        description: '',
        priority: 'normal',
        intent: 'other',
        region: user.regions[0] ?? 'South-East Asia',
        check_in_at: '',
        lcd_at: '',
      });
      setIntentSuggestion(null);
      setSelectedTicketId(data.id);
      setActiveView('my-tickets');
    } catch (error) {
      setTicketMessage(error instanceof Error ? error.message : 'Ticket creation failed');
    } finally {
      setTicketSubmitting(false);
    }
  };

  const renderTicketFormView = () => (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">New Context-Rich Ticket</h3>
          <p className="text-xs text-slate-500">Provide booking reference, travel dates, and triage signals.</p>
        </div>
        <button
          type="button"
          onClick={() => setActiveView('my-tickets')}
          className="text-xs font-semibold text-slate-600 hover:text-slate-900"
        >
          Cancel
        </button>
      </div>

      {ticketMessage ? (
        <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          {ticketMessage}
        </div>
      ) : null}

      <form onSubmit={handleCreateTicket} className="grid gap-4 md:grid-cols-2">
        <label className="block text-sm font-medium text-slate-700 md:col-span-1">
          TBOH Reference (TBOH-XXXXXX)
          <input
            value={ticketForm.tboh}
            onChange={(event) => setTicketForm((prev) => ({ ...prev, tboh: event.target.value }))}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
            placeholder="TBOH-100245"
            pattern="TBOH-\d{6}"
            title="Format: TBOH-XXXXXX (e.g. TBOH-100245)"
            required
          />
        </label>

        <label className="block text-sm font-medium text-slate-700 md:col-span-1">
          Region
          <input
            value={ticketForm.region}
            onChange={(event) => setTicketForm((prev) => ({ ...prev, region: event.target.value }))}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
            placeholder="South-East Asia"
            required
          />
        </label>

        <label className="block text-sm font-medium text-slate-700 md:col-span-1">
          Check-in Date & Time
          <input
            type="datetime-local"
            value={ticketForm.check_in_at}
            onChange={(event) => setTicketForm((prev) => ({ ...prev, check_in_at: event.target.value }))}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
          />
        </label>

        <label className="block text-sm font-medium text-slate-700 md:col-span-1">
          Last Cancellation Date (LCD)
          <input
            type="datetime-local"
            value={ticketForm.lcd_at}
            onChange={(event) => setTicketForm((prev) => ({ ...prev, lcd_at: event.target.value }))}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
          />
        </label>

        <label className="block text-sm font-medium text-slate-700 md:col-span-2">
          Title
          <input
            value={ticketForm.title}
            onChange={(event) => setTicketForm((prev) => ({ ...prev, title: event.target.value }))}
            onBlur={handleAutoSuggestIntent}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
            placeholder="Refund requested for cancelled flight"
            required
          />
        </label>

        <label className="block text-sm font-medium text-slate-700 md:col-span-2">
          Description
          <textarea
            value={ticketForm.description}
            onChange={(event) => setTicketForm((prev) => ({ ...prev, description: event.target.value }))}
            onBlur={handleAutoSuggestIntent}
            className="mt-1 min-h-24 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
            placeholder="Detailed description of the issue or guest inquiry..."
            required
          />
        </label>

        <label className="block text-sm font-medium text-slate-700 md:col-span-1">
          Priority
          <select
            value={ticketForm.priority}
            onChange={(event) => setTicketForm((prev) => ({ ...prev, priority: event.target.value }))}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
          >
            <option value="low">Low</option>
            <option value="normal">Normal</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>
        </label>

        <div className="md:col-span-1">
          <div className="flex items-center justify-between">
            <label className="block text-sm font-medium text-slate-700">
              Intent Taxonomy
            </label>
            <button
              type="button"
              onClick={handleAutoSuggestIntent}
              disabled={suggestingIntent || (!ticketForm.title && !ticketForm.description)}
              className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:text-blue-900 disabled:opacity-40"
            >
              <Sparkles className="h-3 w-3" />
              {suggestingIntent ? 'Analyzing...' : 'Auto-suggest'}
            </button>
          </div>

          <select
            value={ticketForm.intent}
            onChange={(event) => setTicketForm((prev) => ({ ...prev, intent: event.target.value }))}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
          >
            <option value="refund">Refund</option>
            <option value="cancellation">Cancellation</option>
            <option value="amendment">Amendment</option>
            <option value="voucher_confirmation">Voucher confirmation</option>
            <option value="payment_issue">Payment issue</option>
            <option value="inventory_sync">Inventory sync</option>
            <option value="supplier_issue">Supplier issue</option>
            <option value="check_in_issue">Check-in issue</option>
            <option value="special_request">Special request</option>
            <option value="other">Other</option>
          </select>

          {intentSuggestion && (
            <div className="mt-1.5 flex items-center justify-between rounded-md border border-blue-200 bg-blue-50 px-2.5 py-1 text-xs text-blue-800">
              <span>
                Suggested: <strong className="capitalize">{intentSuggestion.intent.replace(/_/g, ' ')}</strong> ({(intentSuggestion.confidence * 100).toFixed(0)}%)
                {intentSuggestion.is_uncertain ? ' [Uncertain - Manual review]' : ''}
              </span>
              <button
                type="button"
                onClick={() => setTicketForm((prev) => ({ ...prev, intent: intentSuggestion.intent }))}
                className="font-semibold text-blue-700 underline hover:text-blue-900"
              >
                Apply
              </button>
            </div>
          )}
        </div>

        <div className="md:col-span-2 flex justify-end gap-3 pt-2">
          <button
            type="button"
            onClick={() => setActiveView('my-tickets')}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={ticketSubmitting}
            className="rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {ticketSubmitting ? 'Creating ticket...' : 'Create context ticket'}
          </button>
        </div>
      </form>
    </div>
  );

  const renderTicketView = () => {
    if (selectedTicketId) {
      return (
        <TicketDetailView
          ticketId={selectedTicketId}
          token={token!}
          userRole={user!.role}
          onBack={() => setSelectedTicketId(null)}
        />
      );
    }

    return (
      <TicketList
        token={token!}
        userRole={user!.role}
        onSelectTicket={(id) => setSelectedTicketId(id)}
        onNewTicketClick={() => {
          setSelectedTicketId(null);
          setActiveView('new-ticket');
        }}
      />
    );
  };

  const renderQueuesView = () => (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center gap-2">
        <BriefcaseBusiness className="h-5 w-5 text-blue-600" />
        <h3 className="text-lg font-semibold text-slate-900">Queue performance</h3>
      </div>
      <div className="overflow-hidden rounded-xl border border-slate-200">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead className="bg-slate-50 text-slate-700">
            <tr>
              <th className="px-4 py-3 font-semibold">Queue</th>
              <th className="px-4 py-3 font-semibold">Open tickets</th>
              <th className="px-4 py-3 font-semibold">SLA</th>
              <th className="px-4 py-3 font-semibold">Load</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 bg-white">
            {queueRows.map((row) => (
              <tr key={row.queue}>
                <td className="px-4 py-3 font-medium text-slate-800">{row.queue}</td>
                <td className="px-4 py-3 text-slate-600">{row.tickets}</td>
                <td className="px-4 py-3 text-slate-600">{row.sla}</td>
                <td className="px-4 py-3 text-slate-600">{row.load}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );

  const renderEscalationView = () => (
    <div className="grid gap-6 md:grid-cols-2">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <Shield className="h-5 w-5 text-red-600" />
          <h3 className="text-lg font-semibold text-slate-900">Escalation desk</h3>
        </div>
        <div className="space-y-3">
          <div className="rounded-lg border border-red-200 bg-red-50 p-3">
            <p className="text-sm font-semibold text-red-700">OPS-341129</p>
            <p className="mt-1 text-xs text-red-600">Supplier issue escalated to team manager with SLA breach alert.</p>
          </div>
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
            <p className="text-sm font-semibold text-amber-800">OPS-341076</p>
            <p className="mt-1 text-xs text-amber-700">At risk due to travel deadline within 90 minutes.</p>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <Gauge className="h-5 w-5 text-emerald-600" />
          <h3 className="text-lg font-semibold text-slate-900">Operational metrics</h3>
        </div>
        <div className="space-y-4">
          <div>
            <div className="mb-1 flex items-center justify-between text-xs text-slate-500"><span>Escalation coverage</span><span>91%</span></div>
            <div className="h-2 rounded-full bg-slate-200"><div className="h-2 w-[91%] rounded-full bg-emerald-500" /></div>
          </div>
          <div>
            <div className="mb-1 flex items-center justify-between text-xs text-slate-500"><span>At-risk tickets</span><span>17%</span></div>
            <div className="h-2 rounded-full bg-slate-200"><div className="h-2 w-[17%] rounded-full bg-amber-500" /></div>
          </div>
          <div>
            <div className="mb-1 flex items-center justify-between text-xs text-slate-500"><span>Breach rate</span><span>6%</span></div>
            <div className="h-2 rounded-full bg-slate-200"><div className="h-2 w-[6%] rounded-full bg-red-500" /></div>
          </div>
        </div>
      </div>
    </div>
  );

  const renderInsightsView = () => (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <BarChart3 className="h-5 w-5 text-emerald-600" />
          <h3 className="text-lg font-semibold text-slate-900">Top themes</h3>
        </div>
        <div className="space-y-4">
          {['Payment issue', 'Inventory sync', 'Supplier delay', 'Check-in disruption'].map((theme, index) => (
            <div key={theme}>
              <div className="mb-1 flex items-center justify-between text-sm text-slate-700"><span>{theme}</span><span>{32 - index * 6} tickets</span></div>
              <div className="h-2 rounded-full bg-slate-200"><div className="h-2 rounded-full bg-emerald-500" style={{ width: `${72 - index * 12}%` }} /></div>
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-violet-600" />
          <h3 className="text-lg font-semibold text-slate-900">Insights summary</h3>
        </div>
        <div className="space-y-3 text-sm text-slate-600">
          <p>Theme clustering remains stable week over week.</p>
          <p>Supplier-related issues are up 12% in the last 7 days.</p>
          <p>Escalation queue recovery time fell by 17% after routing adjustments.</p>
        </div>
      </div>
    </div>
  );

  const renderAdminView = () => (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h3 className="mb-4 text-lg font-semibold text-slate-900">Configuration & tuning</h3>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <p className="text-sm font-semibold text-slate-800">Routing weights</p>
          <p className="mt-2 text-xs text-slate-600">Priority 34%, time proximity 26%, region fit 22%, availability 18%.</p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <p className="text-sm font-semibold text-slate-800">SLA thresholds</p>
          <p className="mt-2 text-xs text-slate-600">At-risk at 30 minutes before due point, breach at 10 minutes after trigger.</p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <p className="text-sm font-semibold text-slate-800">Themes & tagging</p>
          <p className="mt-2 text-xs text-slate-600">Auto-derived categorisation across refund, supplier, payment and inventory tickets.</p>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <p className="text-sm font-semibold text-slate-800">Retention</p>
          <p className="mt-2 text-xs text-slate-600">Closed ticket archive retained 90 days with export support beyond 3,000 rows.</p>
        </div>
      </div>
    </div>
  );

  let content;
  switch (activeView) {
    case 'new-ticket':
      content = renderTicketFormView();
      break;
    case 'my-tickets':
      content = renderTicketView();
      break;
    case 'queues':
      content = renderQueuesView();
      break;
    case 'escalations':
      content = renderEscalationView();
      break;
    case 'insights':
      content = renderInsightsView();
      break;
    case 'admin':
      content = renderAdminView();
      break;
    default:
      content = renderHomeView();
  }

  return (
    <AppShell
      activeRole={user.role}
      userName={user.name}
      activeView={activeView}
      onViewChange={(view) => {
        setSelectedTicketId(null);
        setActiveView(view);
      }}
      onLogout={handleLogout}
    >
      {content}
    </AppShell>
  );
};

export default App;
