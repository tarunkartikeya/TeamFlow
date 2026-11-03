import React, { useState, useEffect } from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import {
  LayoutDashboard,
  FolderKanban,
  CheckSquare,
  Users,
  BarChart3,
  CreditCard,
  Settings,
  Bell,
  LogOut,
  ShieldAlert,
  ChevronDown,
  Building,
  User,
  Sparkles
} from 'lucide-react';

export default function AppLayout() {
  const { user, organizations, activeOrg, switchOrganization, logout, isSuperAdmin } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showOrgDropdown, setShowOrgDropdown] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    api.get('/notifications/')
      .then((res) => setNotifications(res.data?.results || res.data || []))
      .catch(() => {});
  }, []);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const markAllRead = () => {
    api.post('/notifications/mark_all_read/').then(() => {
      setNotifications(notifications.map((n) => ({ ...n, is_read: true })));
    });
  };

  const navItems = [
    { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { label: 'Projects', path: '/projects', icon: FolderKanban },
    { label: 'Tasks & Kanban', path: '/tasks', icon: CheckSquare },
    { label: 'Team Members', path: '/team', icon: Users },
    { label: 'Usage Analytics', path: '/usage', icon: BarChart3 },
    { label: 'Billing & Invoices', path: '/billing', icon: CreditCard },
    { label: 'Workspace Settings', path: '/settings', icon: Settings },
  ];

  return (
    <div className="flex h-screen bg-gray-950 text-gray-100 overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 bg-gray-900 border-r border-gray-800 flex flex-col justify-between z-20">
        <div>
          {/* Logo & Brand */}
          <div className="h-16 flex items-center px-6 border-b border-gray-800 justify-between">
            <div className="flex items-center gap-3 cursor-pointer" onClick={() => navigate('/dashboard')}>
              <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-indigo-400 flex items-center justify-center shadow-lg shadow-indigo-500/20">
                <Sparkles className="h-5 w-5 text-white" />
              </div>
              <div>
                <span className="font-extrabold text-lg tracking-tight bg-gradient-to-r from-white via-gray-200 to-gray-400 bg-clip-text text-transparent">
                  TEAMFLOW
                </span>
                <span className="block text-[10px] uppercase font-semibold text-indigo-400 tracking-wider">
                  Enterprise SaaS
                </span>
              </div>
            </div>
          </div>

          {/* Organization Switcher */}
          <div className="px-4 py-3 border-b border-gray-800/60 relative">
            <button
              onClick={() => setShowOrgDropdown(!showOrgDropdown)}
              className="w-full flex items-center justify-between p-2.5 rounded-lg bg-gray-800/40 hover:bg-gray-800 text-left border border-gray-700/50 transition-colors"
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="h-7 w-7 rounded bg-indigo-500/20 border border-indigo-500/40 flex items-center justify-center shrink-0">
                  <Building className="h-4 w-4 text-indigo-400" />
                </div>
                <div className="truncate">
                  <p className="text-xs font-semibold text-gray-200 truncate">
                    {activeOrg?.name || 'Select Workspace'}
                  </p>
                  <p className="text-[10px] text-gray-400 uppercase font-medium">
                    {activeOrg?.role?.replace('_', ' ') || 'Member'}
                  </p>
                </div>
              </div>
              <ChevronDown className="h-4 w-4 text-gray-400 shrink-0 ml-1" />
            </button>

            {showOrgDropdown && (
              <div className="absolute top-16 left-4 right-4 bg-gray-900 border border-gray-800 rounded-lg shadow-2xl p-2 z-50">
                <p className="text-[10px] font-semibold text-gray-400 uppercase px-2 py-1">Your Workspaces</p>
                {organizations.map((org) => (
                  <button
                    key={org.id}
                    onClick={() => {
                      switchOrganization(org);
                      setShowOrgDropdown(false);
                    }}
                    className={`w-full flex items-center justify-between px-3 py-2 text-xs rounded-md text-left transition ${
                      activeOrg?.id === org.id ? 'bg-indigo-600 text-white font-medium' : 'text-gray-300 hover:bg-gray-800'
                    }`}
                  >
                    <span className="truncate">{org.name}</span>
                    <span className="text-[9px] uppercase px-1.5 py-0.5 rounded bg-black/30 text-gray-300">{org.role}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Navigation Links */}
          <nav className="p-3 space-y-1">
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30'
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

        {/* Bottom Section */}
        <div className="p-4 border-t border-gray-800 space-y-3">
          {isSuperAdmin && (
            <NavLink
              to="/admin/platform"
              className="flex items-center gap-2.5 px-3 py-2 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-400 text-xs font-semibold hover:bg-amber-500/20 transition"
            >
              <ShieldAlert className="h-4 w-4" />
              <span>Platform Super Admin</span>
            </NavLink>
          )}

          {/* User profile card */}
          <div className="flex items-center justify-between pt-2">
            <div className="flex items-center gap-2.5 min-w-0 cursor-pointer" onClick={() => navigate('/profile')}>
              <div className="h-8 w-8 rounded-full bg-gradient-to-tr from-gray-700 to-gray-600 flex items-center justify-center text-xs font-bold text-white shrink-0">
                {user?.first_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U'}
              </div>
              <div className="truncate">
                <p className="text-xs font-medium text-gray-200 truncate">{user?.full_name || user?.email}</p>
                <p className="text-[10px] text-gray-500 truncate">{user?.email}</p>
              </div>
            </div>
            <button
              onClick={logout}
              title="Sign Out"
              className="p-1.5 rounded-lg text-gray-400 hover:text-rose-400 hover:bg-gray-800 transition"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top Header */}
        <header className="h-16 bg-gray-900/60 backdrop-blur-md border-b border-gray-800 flex items-center justify-between px-8 z-10">
          <div className="flex items-center gap-4">
            <h1 className="text-sm font-medium text-gray-400">
              Workspace: <span className="font-semibold text-gray-100">{activeOrg?.name || 'Overview'}</span>
            </h1>
          </div>

          <div className="flex items-center gap-4">
            {/* Notification Bell */}
            <div className="relative">
              <button
                onClick={() => setShowNotifications(!showNotifications)}
                className="relative p-2 rounded-lg text-gray-400 hover:text-white hover:bg-gray-800 transition"
              >
                <Bell className="h-5 w-5" />
                {unreadCount > 0 && (
                  <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-indigo-500 ring-2 ring-gray-900" />
                )}
              </button>

              {showNotifications && (
                <div className="absolute right-0 mt-2 w-80 bg-gray-900 border border-gray-800 rounded-xl shadow-2xl p-4 z-50">
                  <div className="flex items-center justify-between pb-3 border-b border-gray-800">
                    <span className="text-xs font-semibold text-gray-200">Notifications ({unreadCount} new)</span>
                    {unreadCount > 0 && (
                      <button onClick={markAllRead} className="text-[11px] text-indigo-400 hover:underline">
                        Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-64 overflow-y-auto divide-y divide-gray-800/60 mt-2">
                    {notifications.length === 0 ? (
                      <p className="text-xs text-gray-500 text-center py-4">No notifications yet</p>
                    ) : (
                      notifications.map((n) => (
                        <div key={n.id} className="py-2.5 text-xs">
                          <p className="font-medium text-gray-200">{n.title}</p>
                          <p className="text-gray-400 text-[11px] mt-0.5">{n.message}</p>
                          <span className="text-[9px] text-gray-500 mt-1 block">
                            {new Date(n.created_at).toLocaleDateString()}
                          </span>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="h-4 w-px bg-gray-800" />

            {/* Quick Status Tag */}
            <div className="flex items-center gap-2 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-medium">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
              <span>Multi-Tenant RLS Active</span>
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 overflow-y-auto p-8 bg-gray-950">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
