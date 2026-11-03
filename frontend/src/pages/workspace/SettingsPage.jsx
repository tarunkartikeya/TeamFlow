import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Building, Globe, Shield, Save } from 'lucide-react';

export default function SettingsPage() {
  const [org, setOrg] = useState({ name: '', website: '', max_members: 5, max_api_requests_per_month: 1000 });
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.get('/organizations/current/').then((res) => setOrg(res.data));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    try {
      await api.patch('/organizations/current/', { name: org.name, website: org.website });
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err) {
      alert(err.response?.data?.error || 'Failed to update settings');
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Workspace Settings</h2>
        <p className="text-xs text-gray-400">Configure organization profile, domain, and security policies</p>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6 shadow-xl space-y-4">
        {saved && (
          <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-semibold">
            Organization settings updated successfully.
          </div>
        )}

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-300 mb-1">Organization Name</label>
            <input
              type="text"
              required
              value={org.name || ''}
              onChange={(e) => setOrg({ ...org, name: e.target.value })}
              className="w-full bg-gray-950 border border-gray-800 rounded-xl px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-300 mb-1">Company Website</label>
            <input
              type="url"
              value={org.website || ''}
              onChange={(e) => setOrg({ ...org, website: e.target.value })}
              placeholder="https://example.com"
              className="w-full bg-gray-950 border border-gray-800 rounded-xl px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div className="pt-2">
            <button
              type="submit"
              className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-semibold shadow-lg shadow-indigo-600/30 transition"
            >
              <Save className="h-4 w-4" />
              <span>Save Changes</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
