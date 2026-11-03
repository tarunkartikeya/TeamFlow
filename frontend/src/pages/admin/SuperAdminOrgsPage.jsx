import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Building2, Shield, Power } from 'lucide-react';

export default function SuperAdminOrgsPage() {
  const [orgs, setOrgs] = useState([]);

  const fetchOrgs = () => {
    api.get('/organizations/').then((res) => setOrgs(res.data?.results || res.data || []));
  };

  useEffect(() => {
    fetchOrgs();
  }, []);

  const toggleStatus = async (id) => {
    await api.post(`/organizations/${id}/toggle_status/`);
    fetchOrgs();
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Registered Organizations</h2>
        <p className="text-xs text-gray-400">Global tenant management, resource quotas, and activation states</p>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden shadow-xl">
        <table className="w-full text-left text-xs">
          <thead className="bg-gray-950/60 border-b border-gray-800 text-gray-400 uppercase font-semibold">
            <tr>
              <th className="p-4">Organization Name</th>
              <th className="p-4">Slug Identifier</th>
              <th className="p-4">Subscription Plan</th>
              <th className="p-4">API Quota</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800/60">
            {orgs.map((o) => (
              <tr key={o.id} className="hover:bg-gray-800/20">
                <td className="p-4 font-bold text-white">{o.name}</td>
                <td className="p-4 font-mono text-gray-400">{o.slug}</td>
                <td className="p-4 font-semibold text-indigo-400">{o.active_subscription_plan}</td>
                <td className="p-4 text-gray-300">{o.max_api_requests_per_month.toLocaleString()} req/mo</td>
                <td className="p-4">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    o.is_active ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                    'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                  }`}>
                    {o.is_active ? 'ACTIVE' : 'SUSPENDED'}
                  </span>
                </td>
                <td className="p-4 text-right">
                  <button
                    onClick={() => toggleStatus(o.id)}
                    className={`px-3 py-1 rounded-lg text-[10px] font-bold transition ${
                      o.is_active
                        ? 'bg-rose-500/20 hover:bg-rose-500 text-rose-300 hover:text-white'
                        : 'bg-emerald-500/20 hover:bg-emerald-500 text-emerald-300 hover:text-white'
                    }`}
                  >
                    {o.is_active ? 'Suspend' : 'Activate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
