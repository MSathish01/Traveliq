import React, { useState, useEffect, useMemo } from 'react';
import { AppShell } from './foundation/AppShell';
import { StatusBadge, SlaBadge } from './foundation/StatusBadge';
import { LoadingSpinner } from './foundation/LoadingSpinner';
import { ErrorBanner } from './foundation/ErrorBanner';
import { TicketDetailView } from './tickets/TicketDetailView';
import { TicketList } from './tickets/TicketList';
import { QueuesView } from './queues/QueuesView';
import { LeadDashboardView } from './dashboard/LeadDashboardView';
import { InsightsView } from './insights/InsightsView';
import { ReportsView } from './reports/ReportsView';
import { AuditView } from './admin/AuditView';
import { ConfigView } from './admin/ConfigView';
import { UsersAdminView } from './admin/UsersAdminView';
import { ArchiveView } from './admin/ArchiveView';
import { IntakeReviewView } from './intake/IntakeReviewView';
import { ForbiddenView } from './system/SystemViews';
import {
  CheckCircle2,
  Clock,
  Layers,
  ArrowRight,
  ShieldCheck,
  Server,
  Sparkles,
  Zap,
  User,
  AlertTriangle,
  Crown,
  Settings,
  Building2,
  Lock,
  Mail,
  ChevronRight,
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

const DEMO_ACCOUNTS = [
  {
    role: 'agent',
    displayRole: 'Frontline Agent',
    name: 'Sarah Connor',
    email: 'agent1@opsdesk.example.test',
    badge: 'Tier-1 Queue',
    defaultView: 'queues',
    icon: User,
    iconColor: 'text-blue-600',
    iconBg: 'bg-blue-50 border-blue-200/80',
  },
  {
    role: 'escalation_manager',
    displayRole: 'Emergency Specialist',
    name: 'Carlos Ruiz',
    email: 'em1@opsdesk.example.test',
    badge: 'Disruptions (<24h)',
    defaultView: 'escalations',
    icon: AlertTriangle,
    iconColor: 'text-amber-600',
    iconBg: 'bg-amber-50 border-amber-200/80',
  },
  {
    role: 'lead',
    displayRole: 'Team Lead',
    name: 'Elena Rostova',
    email: 'lead@opsdesk.example.test',
    badge: 'Supervisor & Save Window',
    defaultView: 'insights',
    icon: Crown,
    iconColor: 'text-indigo-600',
    iconBg: 'bg-indigo-50 border-indigo-200/80',
  },
  {
    role: 'admin',
    displayRole: 'Operations Admin',
    name: 'Dev Admin',
    email: 'admin@opsdesk.example.test',
    badge: 'System Admin & Config',
    defaultView: 'config',
    icon: Settings,
    iconColor: 'text-slate-700',
    iconBg: 'bg-slate-100 border-slate-200',
  },
  {
    role: 'requester',
    displayRole: 'Agency Requester',
    name: 'John Requester',
    email: 'requester@northstar.example.test',
    badge: 'Agency Self-Service',
    defaultView: 'my-tickets',
    icon: Building2,
    iconColor: 'text-emerald-600',
    iconBg: 'bg-emerald-50 border-emerald-200/80',
  },
];

export const App: React.FC = () => {
  const [token, setToken] = useState<string | null>(() => window.sessionStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [sessionLoading, setSessionLoading] = useState(Boolean(token));
  const [loginEmail, setLoginEmail] = useState('agent1@opsdesk.example.test');
  const [loginPassword, setLoginPassword] = useState('DemoOpsDesk2026!');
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
  const [intentError, setIntentError] = useState<string | null>(null);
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

  const resetTicketDraft = () => {
    setTicketForm({
      tboh: '',
      title: '',
      description: '',
      priority: 'normal',
      intent: 'other',
      region: 'South-East Asia',
      check_in_at: '',
      lcd_at: '',
    });
    setIntentSuggestion(null);
    setIntentError(null);
    setTicketMessage(null);
  };

  const executeLogin = async (emailToUse: string, passwordToUse: string) => {
    setLoginLoading(true);
    setAuthError(null);
    setAuthNotice(null);
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 8000);
    try {
      const response = await fetch('/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: emailToUse, password: passwordToUse }),
        signal: controller.signal,
      });

      const contentType = response.headers.get('content-type') || '';
      const data = contentType.includes('application/json') ? await response.json() : null;

      if (!response.ok || !data?.access_token) {
        throw new Error(
          data?.error?.message ??
            data?.detail ??
            `Sign in failed (HTTP ${response.status}). Ensure the OpsDesk backend is running.`,
        );
      }

      window.sessionStorage.setItem(TOKEN_KEY, data.access_token);
      resetTicketDraft();
      setSelectedTicketId(null);
      setUser(data.user);
      setToken(data.access_token);
      setLoginPassword('');
      const roleToView: Record<string, string> = {
        agent: 'queues',
        escalation_manager: 'escalations',
        lead: 'insights',
        admin: 'config',
        requester: 'my-tickets',
      };
      setActiveView(roleToView[data.user.role] || 'home');
    } catch (loginError) {
      if (loginError instanceof DOMException && loginError.name === 'AbortError') {
        setAuthError('Sign in timed out. The server may be waking up — please try again in a few seconds.');
      } else {
        setAuthError(loginError instanceof Error ? loginError.message : 'Sign in failed');
      }
    } finally {
      window.clearTimeout(timeoutId);
      setLoginLoading(false);
      setSessionLoading(false);
    }
  };

  const handleLogin = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    await executeLogin(loginEmail, loginPassword);
  };

  const handleQuickSelect = (account: (typeof DEMO_ACCOUNTS)[0]) => {
    setLoginEmail(account.email);
    setLoginPassword('DemoOpsDesk2026!');
    void executeLogin(account.email, 'DemoOpsDesk2026!');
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
    resetTicketDraft();
    setSelectedTicketId(null);
    setActiveView('home');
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
      <main className="min-h-screen flex items-center justify-center bg-app-bg px-3 sm:px-4 py-6 sm:py-8">
        <section className="w-full max-w-xl rounded-panel border border-app-border bg-app-surface p-6 sm:p-8">
          {/* Header */}
          <div className="mb-6 flex items-start gap-3 sm:gap-3.5 border-b border-app-border pb-4">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-control bg-accent-tint border border-app-border-strong text-accent">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-semibold tracking-tight text-ink-primary">OpsDesk sign in</h1>
              <p className="mt-0.5 text-[13px] text-ink-secondary">
                Travel operations ticketing, routing, and SLA workspace
              </p>
            </div>
          </div>

          {/* Quick Demo Access */}
          <div className="mb-6">
            <div className="mb-2 flex items-center justify-between">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-ink-secondary">
                <Zap className="h-3.5 w-3.5 text-accent" />
                Demo accounts (one-click sign in)
              </div>
              <span className="text-xs text-ink-muted">Synthetic data</span>
            </div>

            <div className="rounded-panel border border-app-border divide-y divide-app-border overflow-hidden bg-app-surface">
              {DEMO_ACCOUNTS.map((acc) => {
                const IconComponent = acc.icon;
                return (
                  <button
                    key={acc.email}
                    type="button"
                    disabled={loginLoading}
                    onClick={() => handleQuickSelect(acc)}
                    className="group flex w-full items-center justify-between px-3 py-2.5 text-left transition hover:bg-app-bg disabled:opacity-50 cursor-pointer"
                    title={`Sign in as ${acc.name} (${acc.displayRole})`}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-control border border-app-border bg-app-subtle text-ink-secondary">
                        <IconComponent className="h-4 w-4" />
                      </div>
                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5 sm:gap-2">
                          <span className="text-[13px] font-semibold text-ink-primary truncate">{acc.displayRole}</span>
                          <span className="text-xs text-ink-secondary font-normal truncate">({acc.name})</span>
                        </div>
                        <div className="font-mono text-xs text-ink-muted truncate max-w-[160px] sm:max-w-none">{acc.email}</div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="hidden sm:inline-block rounded-control bg-app-subtle px-2 py-0.5 text-[11px] font-medium text-ink-secondary">
                        {acc.badge}
                      </span>
                      <span className="flex items-center text-xs font-semibold text-accent group-hover:text-accent-hover transition">
                        Sign in
                        <ChevronRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Divider */}
          <div className="relative mb-5">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-app-border" />
            </div>
            <div className="relative flex justify-center text-xs font-medium">
              <span className="bg-app-surface px-3 text-ink-muted">Or sign in with credentials</span>
            </div>
          </div>

          {authError ? (
            <div role="alert" className="mb-4 rounded-control border border-app-border bg-semantic-danger-bg p-3 text-[13px] text-semantic-danger-text">
              {authError}
            </div>
          ) : null}
          {authNotice ? (
            <div role="status" className="mb-4 rounded-control border border-app-border bg-semantic-warning-bg p-3 text-[13px] text-semantic-warning-text">
              {authNotice}
            </div>
          ) : null}

          {/* Manual Credentials Form */}
          <form onSubmit={handleLogin} className="space-y-4">
            <label className="block text-xs font-medium text-ink-secondary">
              Email
              <div className="relative mt-1">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-ink-muted">
                  <Mail className="h-4 w-4" />
                </div>
                <input
                  type="email"
                  required
                  autoComplete="username"
                  value={loginEmail}
                  onChange={(event) => setLoginEmail(event.target.value)}
                  className="h-9 w-full rounded-control border border-app-border-strong pl-9 pr-3 text-sm font-mono text-ink-primary bg-app-surface"
                />
              </div>
            </label>
            <label className="block text-xs font-medium text-ink-secondary">
              Password
              <div className="relative mt-1">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-ink-muted">
                  <Lock className="h-4 w-4" />
                </div>
                <input
                  type="password"
                  required
                  autoComplete="current-password"
                  value={loginPassword}
                  onChange={(event) => setLoginPassword(event.target.value)}
                  className="h-9 w-full rounded-control border border-app-border-strong pl-9 pr-3 text-sm font-mono text-ink-primary bg-app-surface"
                />
              </div>
            </label>
            <button
              type="submit"
              disabled={loginLoading}
              className="h-9 w-full rounded-control bg-accent hover:bg-accent-hover font-medium text-sm text-white disabled:cursor-wait disabled:opacity-60 transition"
            >
              {loginLoading ? 'Signing in...' : 'Sign in with credentials'}
            </button>
          </form>

          {/* Footer */}
          <div className="mt-6 border-t border-app-border pt-3 text-center">
            <p className="text-xs text-ink-muted">
              Role-based access control &middot; Demo environment with synthetic data
            </p>
          </div>
        </section>
      </main>
    );
  }

  const renderHomeView = () => (
    <>
      {/* Light Theme Workspace Header Card */}
      <div className="rounded-panel bg-app-surface p-5 border border-app-border">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <h2 className="text-xl font-semibold tracking-tight text-ink-primary">Welcome back, {user.name}</h2>
            <p className="mt-1 max-w-2xl text-[13px] text-ink-secondary leading-relaxed">
              Signed in as <span className="font-medium text-ink-primary capitalize">{user.role.replace(/_/g, ' ')}</span>. Queue triage, trip-clock urgency, and multi-agency case linking are active.
            </p>
          </div>
          <div className="flex items-center gap-3 w-full sm:w-auto shrink-0">
            <a
              href="/docs"
              target="_blank"
              rel="noreferrer"
              className="flex h-9 items-center justify-center w-full sm:w-auto rounded-control bg-app-surface hover:bg-app-subtle border border-app-border-strong px-3.5 text-xs font-medium text-ink-primary transition"
            >
              API documentation
              <ArrowRight className="ml-1.5 h-3.5 w-3.5 text-ink-muted" />
            </a>
          </div>
        </div>
      </div>

      {/* Dashboard Metrics / Status Overview */}
      <div className="grid gap-4 md:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-2.5 flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">API Gateway</span>
            <Server className="h-4 w-4 text-blue-600" />
          </div>
          {loading ? (
            <LoadingSpinner size="sm" label="Connecting..." />
          ) : error ? (
            <ErrorBanner message={error} onRetry={fetchHealth} />
          ) : (
            <div>
              <div className="text-lg font-bold text-slate-900">
                {health?.app} v{health?.version}
              </div>
              <p className="mt-1 flex items-center text-xs font-medium text-emerald-600">
                <CheckCircle2 className="mr-1 h-3.5 w-3.5" />
                Service Health: {health?.status.toUpperCase()}
              </p>
              <p className="mt-2 font-mono text-[11px] text-slate-500">Storage Engine: {health?.database}</p>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-2.5 flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Lifecycle Status Tokens</span>
            <Layers className="h-4 w-4 text-slate-600" />
          </div>
          <div className="flex flex-wrap gap-1.5">
            <StatusBadge status="new" size="sm" />
            <StatusBadge status="open" size="sm" />
            <StatusBadge status="pending" size="sm" />
            <StatusBadge status="escalated" size="sm" />
            <StatusBadge status="resolved" size="sm" />
            <StatusBadge status="closed" size="sm" />
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-2.5 flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Trip-Clock SLA Protocol</span>
            <Clock className="h-4 w-4 text-blue-600" />
          </div>
          <div className="flex flex-wrap gap-1.5">
            <SlaBadge slaState="on_track" />
            <SlaBadge slaState="at_risk" />
            <SlaBadge slaState="breached" />
          </div>
          <p className="mt-2 text-[11px] text-slate-500">Dynamic urgency weighting by check-in time and departure proximity.</p>
        </div>
      </div>

      {/* Phase Coverage Cards (Responsive 5 Columns on Wide Screens) */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-blue-600" />
            <h3 className="text-base font-semibold text-slate-900">OpsDesk Architecture & Phase Coverage</h3>
          </div>
          <span className="text-xs font-medium text-slate-500">10 / 10 Phases Deployed</span>
        </div>
        <div className="grid gap-3.5 grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-5">
          {phaseCards.map((phase) => (
            <div key={phase.phase} className="rounded-xl border border-slate-200/80 bg-white p-4 shadow-2xs hover:border-blue-400 hover:shadow-xs transition duration-150">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase tracking-wider text-blue-600">Phase {phase.phase}</span>
                <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                  {phase.status}
                </span>
              </div>
              <h4 className="mb-1 text-xs font-semibold text-slate-900">{phase.title}</h4>
              <p className="text-[11px] leading-relaxed text-slate-500">{phase.text}</p>
            </div>
          ))}
        </div>
      </div>
    </>
  );

  const handleAutoSuggestIntent = async () => {
    const title = ticketForm.title.trim();
    const description = ticketForm.description.trim();
    if (!title || !description) {
      setIntentError('Enter both a title and a description to auto-suggest an intent.');
      return;
    }
    setSuggestingIntent(true);
    setIntentError(null);
    try {
      const res = await fetch('/api/v1/intents/suggest', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title,
          description,
          tboh: ticketForm.tboh || undefined,
        }),
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        setIntentError(
          errData?.detail ??
            errData?.error?.message ??
            `Unable to suggest intent (HTTP ${res.status}).`,
        );
        return;
      }
      const data = await res.json();
      setIntentSuggestion({
        intent: data.intent,
        confidence: data.confidence,
        is_uncertain: data.is_uncertain,
      });
      if (!data.is_uncertain && data.intent !== 'other') {
        setTicketForm((prev) => ({ ...prev, intent: data.intent }));
      }
    } catch {
      setIntentError('Unable to reach the intent suggestion service. Please try again.');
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
          onClick={() => {
            resetTicketDraft();
            setActiveView('my-tickets');
          }}
          className="text-xs font-semibold text-slate-600 hover:text-slate-900"
        >
          Cancel
        </button>
      </div>

      {ticketMessage ? (
        <div className={`mb-4 rounded-lg border px-3 py-2 text-sm ${
          ticketMessage.startsWith('Ticket created') 
            ? 'border-emerald-200 bg-emerald-50 text-emerald-800' 
            : 'border-rose-200 bg-rose-50 text-rose-800'
        }`}>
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
            onChange={(event) => {
              setTicketForm((prev) => ({ ...prev, title: event.target.value }));
              if (intentError) setIntentError(null);
            }}
            onBlur={() => {
              if (ticketForm.title.trim() && ticketForm.description.trim()) {
                void handleAutoSuggestIntent();
              }
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-200"
            placeholder="Refund requested for cancelled flight"
            required
          />
        </label>

        <label className="block text-sm font-medium text-slate-700 md:col-span-2">
          Description
          <textarea
            value={ticketForm.description}
            onChange={(event) => {
              setTicketForm((prev) => ({ ...prev, description: event.target.value }));
              if (intentError) setIntentError(null);
            }}
            onBlur={() => {
              if (ticketForm.title.trim() && ticketForm.description.trim()) {
                void handleAutoSuggestIntent();
              }
            }}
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
              disabled={suggestingIntent || !ticketForm.title.trim() || !ticketForm.description.trim()}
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

          {intentError && (
            <div role="alert" className="mt-1.5 rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs text-rose-700">
              {intentError}
            </div>
          )}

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
            onClick={() => {
              resetTicketDraft();
              setActiveView('my-tickets');
            }}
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
    <QueuesView
      token={token!}
      userRole={user!.role}
      onSelectTicket={(id) => {
        setSelectedTicketId(id);
        setActiveView('my-tickets');
      }}
      onNewTicketClick={() => {
        setSelectedTicketId(null);
        setActiveView('new-ticket');
      }}
    />
  );

  const renderIntakeView = () => (
    <IntakeReviewView
      token={token!}
      onSelectTicket={(id) => {
        setSelectedTicketId(id);
        setActiveView('my-tickets');
      }}
    />
  );

  const renderEscalationView = () => (
    <LeadDashboardView
      token={token!}
      onSelectTicket={(id) => {
        setSelectedTicketId(id);
        setActiveView('my-tickets');
      }}
    />
  );

  const renderInsightsView = () => (
    <InsightsView
      token={token!}
      onSelectTicket={(id) => {
        setSelectedTicketId(id);
        setActiveView('my-tickets');
      }}
    />
  );

  const renderReportsView = () => (
    <ReportsView
      token={token!}
      userRole={user!.role}
      onSelectTicket={(id) => {
        setSelectedTicketId(id);
        setActiveView('my-tickets');
      }}
    />
  );

  const renderConfigView = () => {
    if (!['lead', 'admin'].includes(user!.role)) {
      return <ForbiddenView onBack={() => setActiveView('home')} message="Only Leads and Admins may view or modify system configuration." />;
    }
    return <ConfigView token={token!} />;
  };

  const renderAuditView = () => {
    if (!['lead', 'admin'].includes(user!.role)) {
      return <ForbiddenView onBack={() => setActiveView('home')} message="Only Leads and Admins may access the append-only audit trail." />;
    }
    return <AuditView token={token!} />;
  };

  const renderUsersView = () => {
    if (!['lead', 'admin'].includes(user!.role)) {
      return <ForbiddenView onBack={() => setActiveView('home')} message="Only Leads and Admins may access the user and persona directory." />;
    }
    return <UsersAdminView token={token!} />;
  };

  const renderArchiveView = () => {
    if (!['lead', 'admin'].includes(user!.role)) {
      return <ForbiddenView onBack={() => setActiveView('home')} message="Only Leads and Admins may access archive management." />;
    }
    return <ArchiveView token={token!} />;
  };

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
    case 'intake':
      content = renderIntakeView();
      break;
    case 'escalations':
      content = renderEscalationView();
      break;
    case 'insights':
      content = renderInsightsView();
      break;
    case 'reports':
      content = renderReportsView();
      break;
    case 'config':
    case 'admin':
      content = renderConfigView();
      break;
    case 'audit':
      content = renderAuditView();
      break;
    case 'users':
      content = renderUsersView();
      break;
    case 'archive':
      content = renderArchiveView();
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
