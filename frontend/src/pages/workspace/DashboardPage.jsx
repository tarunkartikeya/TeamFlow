import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import {
  FolderKanban,
  CheckSquare,
  Users,
  BarChart3,
  TrendingUp,
  Clock,
  ArrowUpRight,
  ShieldCheck
} from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

export default function DashboardPage() {
  const { activeOrg } = useAuth();
  const [stats, setStats] = useState({
    projectsCount: 0,
    tasksCount: 0,
    membersCount: 0,
    apiUsage: 0,
    maxQuota: 1000,
  });
  const [analytics, setAnalytics] = useState([]);
  const [recentTasks, setRecentTasks] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get('/projects/'),
      api.get('/tasks/'),
      api.get('/members/'),
      api.get('/usage/analytics/'),
    ])
      .then(([projRes, taskRes, memberRes, usageRes]) => {
        setStats({
          projectsCount: projRes.data?.count || projRes.data?.length || 0,
          tasksCount: taskRes.data?.count || taskRes.data?.length || 0,
          membersCount: memberRes.data?.count || memberRes.data?.length || 0,
          apiUsage: usageRes.data?.current_quota?.used || 0,
          maxQuota: usageRes.data?.current_quota?.max || 1000,
        });
        setAnalytics(usageRes.data?.trends || []);
        setRecentTasks(taskRes.data?.results?.slice(0, 5) || taskRes.data?.slice(0, 5) || []);
      })
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, [activeOrg]);

  const quotaPercent = Math.min(100, Math.round((stats.apiUsage / stats.maxQuota) * 100));

  return (
    <div className="space-y-8">
      {/* Top Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-6 rounded-2xl bg-gradient-to-r from-indigo-900/40 via-purple-900/20 to-gray-900 border border-indigo-500/20">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">
            Welcome back to {activeOrg?.name || 'your workspace'}
          </h2>
          <p className="text-xs text-gray-400 mt-1">
            Real-time multi-tenant telemetry and project tracking.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="px-3 py-1.5 rounded-lg bg-indigo-500/20 border border-indigo-500/40 text-indigo-300 text-xs font-semibold flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4" />
            <span>PostgreSQL RLS Protected</span>
          </div>
        </div>
      </div>

      {/* KPI Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="p-5 rounded-xl bg-gray-900 border border-gray-800 space-y-2">
          <div className="flex items-center justify-between text-gray-400">
            <span className="text-xs font-medium">Active Projects</span>
            <FolderKanban className="h-4 w-4 text-indigo-400" />
          </div>
          <p className="text-3xl font-extrabold text-white">{stats.projectsCount}</p>
          <p className="text-[11px] text-emerald-400 flex items-center gap-1">
            <TrendingUp className="h-3 w-3" /> All systems nominal
          </p>
        </div>

        <div className="p-5 rounded-xl bg-gray-900 border border-gray-800 space-y-2">
          <div className="flex items-center justify-between text-gray-400">
            <span className="text-xs font-medium">Tasks in Progress</span>
            <CheckSquare className="h-4 w-4 text-purple-400" />
          </div>
          <p className="text-3xl font-extrabold text-white">{stats.tasksCount}</p>
          <p className="text-[11px] text-gray-400">Across active kanban workflows</p>
        </div>

        <div className="p-5 rounded-xl bg-gray-900 border border-gray-800 space-y-2">
          <div className="flex items-center justify-between text-gray-400">
            <span className="text-xs font-medium">Workspace Members</span>
            <Users className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="text-3xl font-extrabold text-white">{stats.membersCount}</p>
          <p className="text-[11px] text-indigo-400">Active role assignments</p>
        </div>

        <div className="p-5 rounded-xl bg-gray-900 border border-gray-800 space-y-2">
          <div className="flex items-center justify-between text-gray-400">
            <span className="text-xs font-medium">Metered API Quota</span>
            <BarChart3 className="h-4 w-4 text-amber-400" />
          </div>
          <div className="flex items-baseline justify-between">
            <p className="text-2xl font-extrabold text-white">{stats.apiUsage.toLocaleString()}</p>
            <span className="text-xs text-gray-500">/ {stats.maxQuota.toLocaleString()}</span>
          </div>
          <div className="w-full bg-gray-800 h-1.5 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all ${
                quotaPercent > 80 ? 'bg-rose-500' : 'bg-indigo-500'
              }`}
              style={{ width: `${quotaPercent}%` }}
            />
          </div>
        </div>
      </div>

      {/* Main Charts & Activity Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* API Usage Trends Area Chart */}
        <div className="lg:col-span-2 p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-white">Metered API Request Telemetry</h3>
              <p className="text-xs text-gray-400">Rolling 30-day aggregate consumption history</p>
            </div>
            <span className="text-xs text-indigo-400 font-semibold">{quotaPercent}% Quota Used</span>
          </div>

          <div className="h-64 w-full pt-4">
            {analytics.length === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-gray-500">
                Recording initial requests...
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={analytics}>
                  <defs>
                    <linearGradient id="apiColor" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="date" stroke="#475569" fontSize={10} tickLine={false} />
                  <YAxis stroke="#475569" fontSize={10} tickLine={false} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '11px' }}
                  />
                  <Area type="monotone" dataKey="requests" stroke="#6366f1" strokeWidth={2} fillOpacity={1} fill="url(#apiColor)" />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Recent Tasks Card */}
        <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white">Recent Tasks</h3>
            <span className="text-[10px] text-gray-500 uppercase tracking-wider font-semibold">Priority</span>
          </div>

          <div className="space-y-3">
            {recentTasks.length === 0 ? (
              <p className="text-xs text-gray-500 py-8 text-center">No active tasks logged</p>
            ) : (
              recentTasks.map((t) => (
                <div key={t.id} className="p-3 rounded-lg bg-gray-950/60 border border-gray-800/80 space-y-1">
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-semibold text-gray-200 truncate">{t.title}</p>
                    <span className={`text-[9px] px-1.5 py-0.5 rounded font-bold ${
                      t.priority === 'URGENT' ? 'bg-rose-500/20 text-rose-400' :
                      t.priority === 'HIGH' ? 'bg-amber-500/20 text-amber-400' :
                      'bg-gray-800 text-gray-400'
                    }`}>
                      {t.priority}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-gray-500">
                    <span>{t.project_name || 'General Project'}</span>
                    <span className="text-indigo-400">{t.status}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
