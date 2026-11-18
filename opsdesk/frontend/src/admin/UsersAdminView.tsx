import React, { useState, useEffect } from 'react';
import {
  Building2,
  Copy,
  Check,
  RefreshCw,
  Filter,
  KeyRound,
} from 'lucide-react';
import { LoadingSpinner } from '../foundation/LoadingSpinner';

interface UserItem {
  id: string;
  name: string;
  email: string;
  role: string;
  agency_id: string | null;
  agency_name: string | null;
  regions: string[];
  skills: string[];
  availability: string;
  capacity: number;
  active: boolean;
}

interface UsersAdminViewProps {
  token: string;
}

export const UsersAdminView: React.FC<UsersAdminViewProps> = ({ token }) => {
  const [users, setUsers] = useState<UserItem[]>([]);
  const [demoAccounts, setDemoAccounts] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [roleFilter, setRoleFilter] = useState('');
  const [copiedEmail, setCopiedEmail] = useState<string | null>(null);

  const fetchUsersAndDemo = async () => {
    try {
      setLoading(true);
      setError(null);

      const params = new URLSearchParams();
      if (roleFilter) params.append('role', roleFilter);

      const [usersRes, demoRes] = await Promise.all([
        fetch(`/api/v1/admin/users?${params.toString()}`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch('/api/v1/auth/demo-accounts'),
      ]);

      if (!usersRes.ok) throw new Error(`HTTP ${usersRes.status}: Failed to load users`);
      const usersData = await usersRes.json();
      setUsers(usersData || []);

      if (demoRes.ok) {
        const demoData = await demoRes.json();
        setDemoAccounts(demoData.accounts || null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error fetching user directory');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsersAndDemo();
  }, [roleFilter]);

  const copyToClipboard = (email: string) => {
    navigator.clipboard.writeText(email);
    setCopiedEmail(email);
    setTimeout(() => setCopiedEmail(null), 2000);
  };

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'admin':
        return 'bg-purple-100 text-purple-800 border-purple-200';
      case 'lead':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'escalation_manager':
        return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'agent':
        return 'bg-emerald-100 text-emerald-800 border-emerald-200';
      default:
        return 'bg-slate-100 text-slate-800 border-slate-200';
    }
  };

  const getAvailabilityBadge = (av: string) => {
    switch (av) {
      case 'online':
        return 'bg-emerald-500';
      case 'away':
        return 'bg-amber-500';
      default:
        return 'bg-slate-400';
    }
  };

  return (
    <div className="space-y-6" data-testid="users-admin-view">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Users & Role Directory</h2>
          <p className="text-xs text-slate-500 mt-1">
            Overview of internal operations agents, escalation managers, and external agency requesters.
          </p>
        </div>

        <button
          onClick={fetchUsersAndDemo}
          disabled={loading}
          className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Demo Personas Banner */}
      {demoAccounts && (
        <div className="rounded-xl border border-blue-200 bg-blue-50/70 p-4 shadow-sm">
          <div className="flex items-center space-x-2 mb-2">
            <KeyRound className="w-4 h-4 text-blue-600" />
            <h3 className="text-xs font-bold text-blue-900 uppercase tracking-wider">
              Evaluator Persona Switcher & Demo Credentials
            </h3>
          </div>
          <p className="text-[11px] text-blue-800 mb-3">
            Use these seeded demo logins to experience the exact role-based screens and access boundaries.
            Password is set via <code className="bg-white/80 px-1 py-0.5 rounded font-mono text-blue-950">OPSDESK_DEMO_PASSWORD</code>.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-2 text-xs">
            {/* Requesters */}
            <div className="bg-white p-2.5 rounded-lg border border-blue-200/80 shadow-xs space-y-1">
              <span className="font-bold text-[10px] text-slate-500 uppercase">Requester (Agency)</span>
              {demoAccounts.requesters?.slice(0, 2).map((acc: any) => (
                <div key={acc.id} className="flex items-center justify-between group">
                  <span className="truncate text-[11px] text-slate-800" title={acc.email}>{acc.agency_name}</span>
                  <button
                    onClick={() => copyToClipboard(acc.email)}
                    className="p-1 text-slate-400 hover:text-blue-600"
                    title={`Copy ${acc.email}`}
                  >
                    {copiedEmail === acc.email ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                  </button>
                </div>
              ))}
            </div>

            {/* Agents */}
            <div className="bg-white p-2.5 rounded-lg border border-blue-200/80 shadow-xs space-y-1">
              <span className="font-bold text-[10px] text-slate-500 uppercase">Support Agent</span>
              {demoAccounts.agents?.slice(0, 2).map((acc: any) => (
                <div key={acc.id} className="flex items-center justify-between group">
                  <span className="truncate text-[11px] text-slate-800" title={acc.email}>{acc.name}</span>
                  <button
                    onClick={() => copyToClipboard(acc.email)}
                    className="p-1 text-slate-400 hover:text-blue-600"
                    title={`Copy ${acc.email}`}
                  >
                    {copiedEmail === acc.email ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                  </button>
                </div>
              ))}
            </div>

            {/* Escalation Managers */}
            <div className="bg-white p-2.5 rounded-lg border border-blue-200/80 shadow-xs space-y-1">
              <span className="font-bold text-[10px] text-slate-500 uppercase">Escalation Manager</span>
              {demoAccounts.escalation_managers?.slice(0, 2).map((acc: any) => (
                <div key={acc.id} className="flex items-center justify-between group">
                  <span className="truncate text-[11px] text-slate-800" title={acc.email}>{acc.name}</span>
                  <button
                    onClick={() => copyToClipboard(acc.email)}
                    className="p-1 text-slate-400 hover:text-blue-600"
                    title={`Copy ${acc.email}`}
                  >
                    {copiedEmail === acc.email ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                  </button>
                </div>
              ))}
            </div>

            {/* Leads */}
            <div className="bg-white p-2.5 rounded-lg border border-blue-200/80 shadow-xs space-y-1">
              <span className="font-bold text-[10px] text-slate-500 uppercase">Team Lead</span>
              {demoAccounts.leads?.map((acc: any) => (
                <div key={acc.id} className="flex items-center justify-between group">
                  <span className="truncate text-[11px] text-slate-800" title={acc.email}>{acc.name}</span>
                  <button
                    onClick={() => copyToClipboard(acc.email)}
                    className="p-1 text-slate-400 hover:text-blue-600"
                    title={`Copy ${acc.email}`}
                  >
                    {copiedEmail === acc.email ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                  </button>
                </div>
              ))}
            </div>

            {/* Admins */}
            <div className="bg-white p-2.5 rounded-lg border border-blue-200/80 shadow-xs space-y-1">
              <span className="font-bold text-[10px] text-slate-500 uppercase">System Admin</span>
              {demoAccounts.admins?.map((acc: any) => (
                <div key={acc.id} className="flex items-center justify-between group">
                  <span className="truncate text-[11px] text-slate-800" title={acc.email}>{acc.name}</span>
                  <button
                    onClick={() => copyToClipboard(acc.email)}
                    className="p-1 text-slate-400 hover:text-blue-600"
                    title={`Copy ${acc.email}`}
                  >
                    {copiedEmail === acc.email ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Role Filter */}
      <div className="flex items-center space-x-3 p-3 bg-white rounded-xl border border-slate-200 shadow-sm text-xs">
        <Filter className="w-4 h-4 text-slate-400" />
        <span className="font-semibold text-slate-600">Filter Role:</span>
        {['', 'requester', 'agent', 'escalation_manager', 'lead', 'admin'].map((r) => (
          <button
            key={r}
            onClick={() => setRoleFilter(r)}
            className={`px-3 py-1 rounded-lg font-medium transition ${
              roleFilter === r
                ? 'bg-slate-900 text-white'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            {r ? r.replace(/_/g, ' ').toUpperCase() : 'ALL ROLES'}
          </button>
        ))}
      </div>

      {/* Directory Table */}
      {loading ? (
        <div className="p-12 text-center bg-white rounded-xl border border-slate-200 shadow-sm">
          <LoadingSpinner />
          <p className="mt-3 text-xs text-slate-500">Loading user directory...</p>
        </div>
      ) : error ? (
        <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-center space-y-3">
          <p className="text-xs text-rose-700 font-semibold">{error}</p>
          <button
            onClick={fetchUsersAndDemo}
            className="px-3 py-1 text-xs bg-rose-600 text-white rounded hover:bg-rose-700 font-medium"
          >
            Retry
          </button>
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-600">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-semibold uppercase text-[10px]">
                <tr>
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Agency / Scope</th>
                  <th className="px-4 py-3">Regions</th>
                  <th className="px-4 py-3">Availability</th>
                  <th className="px-4 py-3 text-right">Capacity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50/70 transition">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-800">{u.name}</div>
                      <div className="text-[11px] font-mono text-slate-400">{u.email}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded-full font-bold text-[10px] border ${getRoleBadge(u.role)}`}>
                        {(u.role || 'user').replace(/_/g, ' ').toUpperCase()}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {u.agency_name ? (
                        <div className="flex items-center space-x-1.5 text-slate-700 font-medium">
                          <Building2 className="w-3.5 h-3.5 text-slate-400" />
                          <span>{u.agency_name}</span>
                        </div>
                      ) : (
                        <span className="text-slate-400">Internal TBO Operations</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {u.regions.map((rg) => (
                          <span key={rg} className="px-1.5 py-0.2 rounded text-[10px] bg-slate-100 text-slate-600">
                            {rg}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center space-x-1.5">
                        <span className={`w-2 h-2 rounded-full ${getAvailabilityBadge(u.availability)}`} />
                        <span className="capitalize text-slate-700">{u.availability}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right font-mono font-semibold text-slate-700">
                      {u.capacity} tickets
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
