import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Sparkles, Lock, Mail, AlertCircle, ArrowRight, ShieldCheck } from 'lucide-react';

export default function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await login(email, password);
      if (data.user?.is_superadmin) {
        navigate('/admin/platform');
      } else {
        navigate('/dashboard');
      }
    } catch (err) {
      setError(err.response?.data?.error || err.response?.data?.detail || 'Invalid email or password credentials.');
    } finally {
      setLoading(false);
    }
  };

  const setCredentials = (demoEmail) => {
    setEmail(demoEmail);
    setPassword('Password123!');
  };

  return (
    <div className="min-h-screen bg-gray-950 flex flex-col justify-center items-center px-4 selection:bg-indigo-500 selection:text-white">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <div className="inline-flex h-12 w-12 rounded-2xl bg-gradient-to-tr from-indigo-600 to-indigo-400 items-center justify-center shadow-xl shadow-indigo-500/25 mb-2">
            <Sparkles className="h-6 w-6 text-white" />
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-white">Sign in to TEAMFLOW</h2>
          <p className="text-xs text-gray-400">Enterprise Multi-Tenant Workspace Authentication</p>
        </div>

        {/* Demo Credentials Quick-Fill Card */}
        <div className="bg-gray-900/80 border border-indigo-500/30 rounded-xl p-3.5 space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-400">
            <ShieldCheck className="h-4 w-4" />
            <span>One-Click Demo Account Autofill</span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setCredentials('superadmin@teamflow.io')}
              className="px-2.5 py-1.5 text-left rounded-lg bg-gray-800/80 hover:bg-gray-800 text-[11px] text-gray-300 transition border border-gray-700/50"
            >
              <span className="font-bold text-amber-400 block">Super Admin</span>
              superadmin@teamflow.io
            </button>
            <button
              type="button"
              onClick={() => setCredentials('owner@acme.com')}
              className="px-2.5 py-1.5 text-left rounded-lg bg-gray-800/80 hover:bg-gray-800 text-[11px] text-gray-300 transition border border-gray-700/50"
            >
              <span className="font-bold text-indigo-400 block">Org Owner (Acme)</span>
              owner@acme.com
            </button>
            <button
              type="button"
              onClick={() => setCredentials('admin@acme.com')}
              className="px-2.5 py-1.5 text-left rounded-lg bg-gray-800/80 hover:bg-gray-800 text-[11px] text-gray-300 transition border border-gray-700/50"
            >
              <span className="font-bold text-emerald-400 block">Org Admin</span>
              admin@acme.com
            </button>
            <button
              type="button"
              onClick={() => setCredentials('member@acme.com')}
              className="px-2.5 py-1.5 text-left rounded-lg bg-gray-800/80 hover:bg-gray-800 text-[11px] text-gray-300 transition border border-gray-700/50"
            >
              <span className="font-bold text-sky-400 block">Team Member</span>
              member@acme.com
            </button>
          </div>
        </div>

        {/* Login Form */}
        <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6 shadow-2xl space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-gray-300 mb-1">Email Address</label>
              <div className="relative">
                <Mail className="h-4 w-4 text-gray-500 absolute left-3 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="w-full bg-gray-950 border border-gray-800 rounded-xl pl-9 pr-3 py-2.5 text-sm text-gray-100 focus:outline-none focus:border-indigo-500 transition"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-xs font-medium text-gray-300">Password</label>
                <Link to="/forgot-password" className="text-[11px] text-indigo-400 hover:underline">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <Lock className="h-4 w-4 text-gray-500 absolute left-3 top-3" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full bg-gray-950 border border-gray-800 rounded-xl pl-9 pr-3 py-2.5 text-sm text-gray-100 focus:outline-none focus:border-indigo-500 transition"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-semibold text-sm text-white shadow-lg shadow-indigo-600/30 transition flex items-center justify-center gap-2"
            >
              {loading ? 'Authenticating...' : 'Sign In'}
              {!loading && <ArrowRight className="h-4 w-4" />}
            </button>
          </form>
        </div>

        <p className="text-center text-xs text-gray-500">
          Don't have an organization workspace?{' '}
          <Link to="/register" className="text-indigo-400 hover:underline font-medium">
            Register new workspace
          </Link>
        </p>
      </div>
    </div>
  );
}
