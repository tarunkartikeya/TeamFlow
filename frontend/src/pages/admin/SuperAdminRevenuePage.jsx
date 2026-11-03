import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Receipt, CheckCircle, AlertCircle } from 'lucide-react';

export default function SuperAdminRevenuePage() {
  const [payments, setPayments] = useState([]);

  useEffect(() => {
    api.get('/billing/payments/?all=true').then((res) => setPayments(res.data?.results || res.data || []));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Platform Payment Monitoring</h2>
        <p className="text-xs text-gray-400">Live payment gateway settlement records and stripe transactions</p>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden shadow-xl">
        <table className="w-full text-left text-xs">
          <thead className="bg-gray-950/60 border-b border-gray-800 text-gray-400 uppercase font-semibold">
            <tr>
              <th className="p-4">Payment ID</th>
              <th className="p-4">Invoice #</th>
              <th className="p-4">Amount</th>
              <th className="p-4">Method</th>
              <th className="p-4">Status</th>
              <th className="p-4">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800/60">
            {payments.length === 0 ? (
              <tr>
                <td colSpan={6} className="p-6 text-center text-gray-500">No payment transactions recorded</td>
              </tr>
            ) : (
              payments.map((p) => (
                <tr key={p.id} className="hover:bg-gray-800/20">
                  <td className="p-4 font-mono text-gray-400">{p.id.substring(0, 8)}...</td>
                  <td className="p-4 font-mono font-semibold text-gray-200">{p.invoice_number}</td>
                  <td className="p-4 font-bold text-emerald-400">${p.amount} {p.currency.toUpperCase()}</td>
                  <td className="p-4 text-gray-300">{p.payment_method}</td>
                  <td className="p-4">
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                      {p.status}
                    </span>
                  </td>
                  <td className="p-4 text-gray-400">{new Date(p.created_at).toLocaleString()}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
