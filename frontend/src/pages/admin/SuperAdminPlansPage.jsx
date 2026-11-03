import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Coins, Edit, Save } from 'lucide-react';

export default function SuperAdminPlansPage() {
  const [plans, setPlans] = useState([]);

  useEffect(() => {
    api.get('/subscriptions/plans/').then((res) => setPlans(res.data?.results || res.data || []));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Subscription Plan Configurator</h2>
        <p className="text-xs text-gray-400">Configure dynamically stored quotas, pricing, and storage allowances</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {plans.map((p) => (
          <div key={p.id} className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-4 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-white">{p.name}</h3>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-400">{p.tier}</span>
            </div>

            <div className="text-3xl font-extrabold text-white">
              ${p.price_monthly}<span className="text-xs text-gray-500 font-normal"> / month</span>
            </div>

            <div className="space-y-2 pt-4 border-t border-gray-800 text-xs text-gray-300">
              <div className="flex justify-between">
                <span className="text-gray-500">Max Team Members:</span>
                <span className="font-semibold text-white">{p.max_members}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">API Requests / Mo:</span>
                <span className="font-semibold text-white">{p.max_api_requests_per_month.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Storage Quota:</span>
                <span className="font-semibold text-white">{p.storage_limit_gb} GB</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
