import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { CreditCard, Download, FileSpreadsheet, Check, Sparkles, AlertCircle } from 'lucide-react';

export default function BillingPage() {
  const [subscription, setSubscription] = useState(null);
  const [invoices, setInvoices] = useState([]);
  const [plans, setPlans] = useState([]);
  const [showUpgradeModal, setShowUpgradeModal] = useState(false);

  const fetchBilling = () => {
    api.get('/subscriptions/current/').then((res) => setSubscription(res.data));
    api.get('/billing/invoices/').then((res) => setInvoices(res.data?.results || res.data || []));
    api.get('/subscriptions/plans/').then((res) => setPlans(res.data?.results || res.data || []));
  };

  useEffect(() => {
    fetchBilling();
  }, []);

  const handleStripeCheckout = async (planId) => {
    try {
      const res = await api.post('/billing/checkout/', { plan_id: planId });
      if (res.data?.mode === 'development_mock') {
        // Run dev mock upgrade directly
        await api.post('/billing/dev-upgrade/', { plan_id: planId });
        alert('Plan upgraded successfully in development mode!');
        setShowUpgradeModal(false);
        fetchBilling();
      } else if (res.data?.url) {
        window.location.href = res.data.url;
      }
    } catch (err) {
      alert(err.response?.data?.error || 'Failed to initiate checkout.');
    }
  };

  const downloadPDF = async (id, invoiceNumber) => {
    try {
      const response = await api.get(`/billing/invoices/${id}/download/`, {
        responseType: 'blob',
      });
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${invoiceNumber || 'invoice'}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert('Failed to download invoice PDF.');
    }
  };

  const exportCSV = async () => {
    try {
      const response = await api.get('/billing/invoices/export/csv/', {
        responseType: 'blob',
      });
      const blob = new Blob([response.data], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'invoices_export.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert('Failed to export invoices CSV.');
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-bold text-white">Subscription & Billing</h2>
        <p className="text-xs text-gray-400">Manage plan tiers, payment methods, and invoice records</p>
      </div>

      {/* Active Subscription Banner */}
      <div className="p-6 rounded-2xl bg-gradient-to-r from-gray-900 to-indigo-950/40 border border-indigo-500/30 flex flex-col md:flex-row md:items-center justify-between gap-6 shadow-xl">
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-400">Current Plan</span>
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
              {subscription?.status || 'ACTIVE'}
            </span>
          </div>
          <h3 className="text-3xl font-extrabold text-white">
            {subscription?.plan_details?.name || 'Free Tier'}
          </h3>
          <p className="text-xs text-gray-400">
            Renews on {subscription?.current_period_end ? new Date(subscription.current_period_end).toLocaleDateString() : 'N/A'}
          </p>
        </div>

        <button
          onClick={() => setShowUpgradeModal(true)}
          className="px-6 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-semibold text-xs text-white shadow-lg shadow-indigo-600/30 transition"
        >
          Change Subscription Plan
        </button>
      </div>

      {/* Invoices List */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden shadow-xl">
        <div className="p-6 border-b border-gray-800 flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-white">Billing History & Invoices</h3>
            <p className="text-xs text-gray-400">Download ReportLab PDF receipts or CSV records</p>
          </div>
          <button
            onClick={exportCSV}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gray-800 hover:bg-gray-700 text-xs font-semibold text-gray-300 transition"
          >
            <FileSpreadsheet className="h-4 w-4" />
            <span>Export CSV</span>
          </button>
        </div>

        <table className="w-full text-left text-xs">
          <thead className="bg-gray-950/60 border-b border-gray-800 text-gray-400 uppercase font-semibold">
            <tr>
              <th className="p-4">Invoice #</th>
              <th className="p-4">Billing Date</th>
              <th className="p-4">Amount</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Download</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800/60">
            {invoices.length === 0 ? (
              <tr>
                <td colSpan={5} className="p-6 text-center text-gray-500">No invoices generated yet</td>
              </tr>
            ) : (
              invoices.map((inv) => (
                <tr key={inv.id} className="hover:bg-gray-800/20">
                  <td className="p-4 font-mono font-semibold text-gray-200">{inv.invoice_number}</td>
                  <td className="p-4 text-gray-400">{new Date(inv.created_at).toLocaleDateString()}</td>
                  <td className="p-4 font-bold text-white">${inv.amount_due} {inv.currency.toUpperCase()}</td>
                  <td className="p-4">
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                      {inv.status}
                    </span>
                  </td>
                  <td className="p-4 text-right">
                    <button
                      onClick={() => downloadPDF(inv.id, inv.invoice_number)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-indigo-600/20 hover:bg-indigo-600 text-indigo-300 hover:text-white transition text-[11px] font-semibold"
                    >
                      <Download className="h-3.5 w-3.5" />
                      <span>PDF</span>
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Upgrade Plan Modal */}
      {showUpgradeModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6 w-full max-w-2xl space-y-6 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-gray-800">
              <h3 className="text-lg font-bold text-white">Select Subscription Plan</h3>
              <button onClick={() => setShowUpgradeModal(false)} className="text-gray-400 hover:text-white text-xs">✕</button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {plans.map((p) => (
                <div key={p.id} className="p-5 rounded-xl bg-gray-950 border border-gray-800 flex flex-col justify-between space-y-4">
                  <div>
                    <h4 className="font-bold text-white">{p.name}</h4>
                    <p className="text-2xl font-extrabold text-indigo-400 mt-2">${p.price_monthly}<span className="text-xs text-gray-500">/mo</span></p>
                    <ul className="space-y-1.5 mt-3 text-[11px] text-gray-400">
                      <li>• {p.max_members} members</li>
                      <li>• {p.max_api_requests_per_month.toLocaleString()} req/mo</li>
                      <li>• {p.storage_limit_gb} GB storage</li>
                    </ul>
                  </div>
                  <button
                    onClick={() => handleStripeCheckout(p.id)}
                    className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold"
                  >
                    Select {p.tier}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
