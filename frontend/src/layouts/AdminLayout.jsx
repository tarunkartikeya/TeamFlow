import React from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  ShieldAlert,
  Building2,
  Users2,
  Coins,
  Receipt,
  FileSpreadsheet,
  ArrowLeft,
  Sparkles
} from 'lucide-react';

export default function AdminLayout() {
  const { user, isSuperAdmin } = useAuth();
  const navigate = useNavigate();

  if (!isSuperAdmin) {
    return (
      <div className="h-screen flex items-center justify-center bg-gray-950 text-gray-100 p-4">
        <div className="max-w-md text-center space-y-4">
          <ShieldAlert className="h-12 w-12 text-rose-500 mx-auto" />
          <h2 className="text-xl font-bold">Platform Super Admin Required</h2>
          <p className="text-sm text-gray-400">
            This portal is restricted to platform owners. Your current account does not have super administrative privileges.
          </p>
          <button
            onClick={() => navigate('/dashboard')}
            className="px-4 py-2 bg-indigo-600 rounded-lg text-sm font-semibold hover:bg-indigo-500 transition"
          >
            Return to Workspace
          </button>
        </div>
      </div>
    );
  }

  const adminNav = [
    { label: 'Platform Overview', path: '/admin/platform', icon: ShieldAlert },
    { label: 'Organizations', path: '/admin/organizations', icon: Building2 },
    { label: 'Subscription Plans', path: '/admin/plans', icon: Coins },
    { label: 'Revenue & Payments', path: '/admin/revenue', icon: Receipt },
    { label: 'System Audit Logs', path: '/admin/audit', icon: FileSpreadsheet },
  ];

  return (
    <div className="flex h-screen bg-gray-950 text-gray-100 overflow-hidden">
      <aside className="w-64 bg-gray-900 border-r border-gray-800 flex flex-col justify-between z-20">
        <div>
          <div className="h-16 flex items-center px-6 border-b border-gray-800 gap-3">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center shadow-lg shadow-amber-500/20">
              <ShieldAlert className="h-5 w-5 text-gray-950" />
            </div>
            <div>
              <span className="font-extrabold text-base tracking-tight text-white">TEAMFLOW</span>
              <span className="block text-[10px] uppercase font-bold text-amber-400 tracking-wider">Super Admin</span>
            </div>
          </div>

          <div className="p-3">
            <button
              onClick={() => navigate('/dashboard')}
              className="w-full flex items-center gap-2 px-3 py-2 rounded-lg bg-gray-800/50 hover:bg-gray-800 text-xs font-semibold text-gray-300 transition mb-3"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              <span>Back to Workspace</span>
            </button>

            <nav className="space-y-1">
              {adminNav.map((item) => (
                <NavLink
                  key={item.path}
                  to={item.path}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-amber-500 text-gray-950 font-bold shadow-md shadow-amber-500/20'
                        : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800/60'
                    }`
                  }
                >
                  <item.icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              ))}
            </nav>
          </div>
        </div>

        <div className="p-4 border-t border-gray-800 text-xs text-gray-500">
          <p className="font-semibold text-gray-400">Platform Control Plane</p>
          <p className="text-[10px] text-gray-600 mt-1">Cross-tenant monitoring active</p>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header className="h-16 bg-gray-900/60 backdrop-blur-md border-b border-gray-800 flex items-center justify-between px-8">
          <div className="text-xs font-semibold text-amber-400 uppercase tracking-wider flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-amber-400 animate-ping" />
            Global Platform Administration
          </div>
          <div className="text-xs text-gray-400">
            Authenticated as: <span className="font-medium text-white">{user?.email}</span>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-8 bg-gray-950">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
