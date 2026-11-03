import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { ShieldAlert } from 'lucide-react';

export default function SuperAdminAuditPage() {
  const [logs, setLogs] = useState([]);

  useEffect(() => {
    api.get('/audit/?all=true').then((res) => setLogs(res.data?.results || res.data || []));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">System Audit Logs</h2>
        <p className="text-xs text-gray-400">Platform-wide audit trail of mutating API operations</p>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden shadow-xl">
        <table className="w-full text-left text-xs">
          <thead className="bg-gray-950/60 border-b border-gray-800 text-gray-400 uppercase font-semibold">
            <tr>
              <th className="p-4">Timestamp</th>
              <th className="p-4">Actor</th>
              <th className="p-4">Action</th>
              <th className="p-4">IP Address</th>
              <th className="p-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800/60">
            {logs.length === 0 ? (
              <tr>
                <td colSpan={5} className="p-6 text-center text-gray-500">No audit events recorded</td>
              </tr>
            ) : (
              logs.map((l) => (
                <tr key={l.id} className="hover:bg-gray-800/20">
                  <td className="p-4 text-gray-400">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="p-4 font-semibold text-white">{l.actor_email || 'System'}</td>
                  <td className="p-4 font-mono text-indigo-400">{l.action}</td>
                  <td className="p-4 font-mono text-gray-500">{l.ip_address || '127.0.0.1'}</td>
                  <td className="p-4">
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 text-emerald-400">
                      {l.status_code}
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
