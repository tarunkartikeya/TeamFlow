import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { BarChart3, Zap, ShieldAlert, Clock, Layers, TrendingUp } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';

export default function UsagePage() {
  const [data, setData] = useState({ trends: [], current_quota: { used: 0, max: 1000, percentage: 0 } });
  const [records, setRecords] = useState([]);
  const [advancedSqlData, setAdvancedSqlData] = useState({ rolling_averages: [], project_velocity: [] });

  useEffect(() => {
    api.get('/usage/analytics/').then((res) => setData(res.data)).catch(() => {});
    api.get('/usage/records/').then((res) => setRecords(res.data?.results || res.data || [])).catch(() => {});
    api.get('/organizations/advanced_analytics/').then((res) => {
      if (res.data) setAdvancedSqlData(res.data);
    }).catch(() => {});
  }, []);

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-white">Usage & Metering Telemetry</h2>
        <p className="text-xs text-gray-400">High-resolution tracking of API requests and billing metrics</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-4">
          <span className="text-xs text-gray-400 font-semibold">Monthly API Consumption</span>
          <div className="flex items-baseline justify-between">
            <p className="text-3xl font-extrabold text-white">{data.current_quota.used.toLocaleString()}</p>
            <span className="text-xs text-gray-500">/ {data.current_quota.max.toLocaleString()} limit</span>
          </div>
          <div className="w-full bg-gray-800 h-2 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all ${
                data.current_quota.percentage > 80 ? 'bg-rose-500' : 'bg-indigo-500'
              }`}
              style={{ width: `${data.current_quota.percentage}%` }}
            />
          </div>
          <p className="text-[11px] text-gray-400">
            {data.current_quota.percentage}% of plan quota consumed for current billing cycle.
          </p>
        </div>

        <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-2">
          <span className="text-xs text-gray-400 font-semibold">Concurrency Locking</span>
          <p className="text-xl font-bold text-emerald-400">Atomic Row Lock</p>
          <p className="text-xs text-gray-400">
            PostgreSQL <code className="text-indigo-400">select_for_update()</code> protects against race condition bursts.
          </p>
        </div>

        <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-2">
          <span className="text-xs text-gray-400 font-semibold">Rate Limit Threshold</span>
          <p className="text-xl font-bold text-white">300 req / minute</p>
          <p className="text-xs text-gray-400">Sliding window rate-limiter prevents denial-of-service abuse.</p>
        </div>
      </div>

      {/* Primary Chart */}
      <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-4">
        <h3 className="text-sm font-bold text-white">30-Day API Telemetry Timeline</h3>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data.trends}>
              <XAxis dataKey="date" stroke="#475569" fontSize={10} />
              <YAxis stroke="#475569" fontSize={10} />
              <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }} />
              <Area type="monotone" dataKey="requests" stroke="#6366f1" fill="#6366f1" fillOpacity={0.2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Advanced PostgreSQL Analytics Section (CTE & Window Functions) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-white">Advanced SQL: 7-Day Rolling Moving Average</h3>
              <p className="text-xs text-gray-400">Computed via PostgreSQL CTE & Analytical Window Functions</p>
            </div>
            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300">
              AVG() OVER (ROWS 6 PRECEDING)
            </span>
          </div>

          <div className="space-y-2 max-h-56 overflow-y-auto">
            {advancedSqlData.rolling_averages?.length === 0 ? (
              <p className="text-xs text-gray-500 py-4 text-center">Aggregating telemetry window...</p>
            ) : (
              advancedSqlData.rolling_averages?.map((item, idx) => (
                <div key={idx} className="p-2.5 rounded-lg bg-gray-950 border border-gray-800/80 flex items-center justify-between text-xs">
                  <div>
                    <span className="text-gray-300 font-mono text-[11px]">{new Date(item.metric_day).toLocaleDateString()}</span>
                    <span className="text-gray-500 ml-2">Top Endpoint: <code className="text-indigo-400">{item.endpoint}</code></span>
                  </div>
                  <div className="text-right">
                    <span className="font-bold text-emerald-400">{item.total_requests} reqs</span>
                    <span className="text-[10px] text-gray-500 block">7-day avg: {item.rolling_avg}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-white">Project Velocity & Task Completion</h3>
              <p className="text-xs text-gray-400">DENSE_RANK() OVER and Correlated Subquery Aggregation</p>
            </div>
            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300">
              DENSE_RANK() OVER
            </span>
          </div>

          <div className="space-y-2 max-h-56 overflow-y-auto">
            {advancedSqlData.project_velocity?.length === 0 ? (
              <p className="text-xs text-gray-500 py-4 text-center">Evaluating project velocities...</p>
            ) : (
              advancedSqlData.project_velocity?.map((proj, idx) => (
                <div key={idx} className="p-2.5 rounded-lg bg-gray-950 border border-gray-800/80 flex items-center justify-between text-xs">
                  <div>
                    <span className="font-bold text-gray-200">#{proj.velocity_rank} {proj.project_name}</span>
                    <span className="text-[10px] text-gray-500 block">{proj.completed_tasks} of {proj.total_tasks} tasks completed</span>
                  </div>
                  <div className="text-right">
                    <span className="font-bold text-indigo-400">{proj.completion_percentage}%</span>
                    <span className="text-[9px] text-gray-500 uppercase block">{proj.project_status}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Request Logs */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden">
        <div className="p-4 border-b border-gray-800 font-bold text-sm text-white">Recent Metered Invocations</div>
        <table className="w-full text-left text-xs">
          <thead className="bg-gray-950/60 text-gray-400 font-semibold uppercase">
            <tr>
              <th className="p-3">Timestamp</th>
              <th className="p-3">Metric</th>
              <th className="p-3">Endpoint Path</th>
              <th className="p-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800/60">
            {records.map((r) => (
              <tr key={r.id} className="hover:bg-gray-800/20">
                <td className="p-3 text-gray-400">{new Date(r.timestamp).toLocaleString()}</td>
                <td className="p-3 font-semibold text-indigo-400">{r.metric_name}</td>
                <td className="p-3 font-mono text-gray-300">{r.endpoint || '/api/projects/'}</td>
                <td className="p-3 text-emerald-400">{r.status_code} OK</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
