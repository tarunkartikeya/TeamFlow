import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Building2, Users2, DollarSign, Activity, TrendingUp, ShieldAlert } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

export default function SuperAdminDashboardPage() {
  const [metrics, setMetrics] = useState({
    total_organizations: 0,
    active_organizations: 0,
    active_subscriptions: 0,
    estimated_mrr: 0,
    total_api_calls: 0,
    revenue_growth: []
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/organizations/platform_metrics/')
      .then((res) => {
        if (res.data) {
          setMetrics(res.data);
        }
      })
      .catch((err) => {
        console.error('Failed to load platform metrics:', err);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-white">Platform Owner Overview</h2>
        <p className="text-xs text-gray-400">Cross-tenant platform telemetry, MRR, and organization health</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="p-5 rounded-2xl bg-gray-900 border border-gray-800 space-y-2">
          <span className="text-xs text-gray-400 font-semibold">Total Organizations</span>
          <p className="text-3xl font-extrabold text-white">{metrics.total_organizations}</p>
          <span className="text-[11px] text-emerald-400">100% tenant isolation active</span>
        </div>

        <div className="p-5 rounded-2xl bg-gray-900 border border-gray-800 space-y-2">
          <span className="text-xs text-gray-400 font-semibold">Active Subscriptions</span>
          <p className="text-3xl font-extrabold text-indigo-400">{metrics.active_subscriptions}</p>
          <span className="text-[11px] text-gray-400">{metrics.active_organizations} active tenants</span>
        </div>

        <div className="p-5 rounded-2xl bg-gray-900 border border-gray-800 space-y-2">
          <span className="text-xs text-gray-400 font-semibold">Estimated MRR</span>
          <p className="text-3xl font-extrabold text-emerald-400">${metrics.estimated_mrr.toLocaleString()}</p>
          <span className="text-[11px] text-emerald-400">↑ Monthly Recurring Revenue</span>
        </div>

        <div className="p-5 rounded-2xl bg-gray-900 border border-gray-800 space-y-2">
          <span className="text-xs text-gray-400 font-semibold">Platform API Calls</span>
          <p className="text-3xl font-extrabold text-amber-400">{metrics.total_api_calls.toLocaleString()}</p>
          <span className="text-[11px] text-gray-400">Across all tenant schemas</span>
        </div>
      </div>

      <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-4">
        <h3 className="text-sm font-bold text-white">Platform Monthly Recurring Revenue (MRR) Growth</h3>
        <div className="h-64 w-full">
          {metrics.revenue_growth && metrics.revenue_growth.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics.revenue_growth}>
                <XAxis dataKey="name" stroke="#475569" fontSize={11} />
                <YAxis stroke="#475569" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }} />
                <Bar dataKey="revenue" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center text-xs text-gray-500">
              {loading ? 'Loading telemetry data...' : 'No revenue records available.'}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
