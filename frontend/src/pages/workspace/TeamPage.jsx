import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Users, UserPlus, Shield, Trash2, Mail } from 'lucide-react';

export default function TeamPage() {
  const [members, setMembers] = useState([]);
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('MEMBER');
  const [loading, setLoading] = useState(false);

  const fetchMembers = () => {
    api.get('/members/').then((res) => {
      setMembers(res.data?.results || res.data || []);
    });
  };

  useEffect(() => {
    fetchMembers();
  }, []);

  const handleInvite = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post('/members/invite/', { email: inviteEmail, role_name: inviteRole });
      setShowInviteModal(false);
      setInviteEmail('');
      fetchMembers();
      alert('Invitation sent successfully!');
    } catch (err) {
      alert(err.response?.data?.error || 'Failed to send invitation');
    } finally {
      setLoading(false);
    }
  };

  const removeMember = async (id) => {
    if (confirm('Are you sure you want to remove this employee from the workspace?')) {
      try {
        await api.delete(`/members/${id}/`);
        fetchMembers();
      } catch (err) {
        alert(err.response?.data?.error || 'Failed to remove member');
      }
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Team Members</h2>
          <p className="text-xs text-gray-400">Manage workspace employees and role-based permissions</p>
        </div>
        <button
          onClick={() => setShowInviteModal(true)}
          className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 rounded-xl text-xs font-semibold text-white shadow-lg shadow-indigo-600/30 transition"
        >
          <UserPlus className="h-4 w-4" />
          <span>Invite Employee</span>
        </button>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden shadow-xl">
        <table className="w-full text-left text-xs">
          <thead className="bg-gray-950/60 border-b border-gray-800 text-gray-400 font-semibold uppercase tracking-wider">
            <tr>
              <th className="p-4">Employee</th>
              <th className="p-4">Role</th>
              <th className="p-4">Status</th>
              <th className="p-4">Joined Date</th>
              <th className="p-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800/60">
            {members.map((m) => (
              <tr key={m.id} className="hover:bg-gray-800/30 transition">
                <td className="p-4">
                  <div className="flex items-center gap-3">
                    <div className="h-8 w-8 rounded-full bg-indigo-600/30 border border-indigo-500/40 flex items-center justify-center font-bold text-indigo-300">
                      {m.user?.first_name?.[0] || m.user?.email?.[0]?.toUpperCase()}
                    </div>
                    <div>
                      <p className="font-semibold text-gray-200">{m.user?.full_name}</p>
                      <p className="text-[11px] text-gray-500">{m.user?.email}</p>
                    </div>
                  </div>
                </td>
                <td className="p-4">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${
                    m.role_name === 'ORGANIZATION_OWNER' ? 'bg-amber-500/10 text-amber-400 border-amber-500/30' :
                    m.role_name === 'ORGANIZATION_ADMIN' ? 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30' :
                    'bg-gray-800 text-gray-300 border-gray-700'
                  }`}>
                    {m.role_name?.replace('_', ' ')}
                  </span>
                </td>
                <td className="p-4">
                  <span className="inline-flex items-center gap-1.5 text-emerald-400 text-[11px]">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                    Active
                  </span>
                </td>
                <td className="p-4 text-gray-400">
                  {new Date(m.created_at).toLocaleDateString()}
                </td>
                <td className="p-4 text-right">
                  {m.role_name !== 'ORGANIZATION_OWNER' && (
                    <button
                      onClick={() => removeMember(m.id)}
                      className="p-1.5 text-gray-500 hover:text-rose-400 transition"
                      title="Remove Member"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Invite Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6 w-full max-w-md space-y-4 shadow-2xl">
            <h3 className="text-lg font-bold text-white">Invite Employee</h3>
            <form onSubmit={handleInvite} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Employee Email Address</label>
                <input
                  type="email"
                  required
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  placeholder="employee@company.com"
                  className="w-full bg-gray-950 border border-gray-800 rounded-xl px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Assigned Role</label>
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value)}
                  className="w-full bg-gray-950 border border-gray-800 rounded-xl px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-indigo-500"
                >
                  <option value="MEMBER">Member (Standard Access)</option>
                  <option value="ORGANIZATION_ADMIN">Organization Admin (Full Projects & Team Control)</option>
                </select>
              </div>

              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowInviteModal(false)}
                  className="px-4 py-2 text-xs font-medium text-gray-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-semibold"
                >
                  {loading ? 'Sending...' : 'Send Invitation'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
