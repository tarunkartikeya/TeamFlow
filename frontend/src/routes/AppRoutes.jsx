import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

// Layouts
import AppLayout from '../layouts/AppLayout';
import AdminLayout from '../layouts/AdminLayout';

// Public Pages
import LandingPage from '../pages/public/LandingPage';
import PricingPage from '../pages/public/PricingPage';
import LoginPage from '../pages/public/LoginPage';
import RegisterPage from '../pages/public/RegisterPage';
import ForgotPasswordPage from '../pages/public/ForgotPasswordPage';

// Workspace Pages
import DashboardPage from '../pages/workspace/DashboardPage';
import ProjectsPage from '../pages/workspace/ProjectsPage';
import TasksPage from '../pages/workspace/TasksPage';
import TeamPage from '../pages/workspace/TeamPage';
import UsagePage from '../pages/workspace/UsagePage';
import BillingPage from '../pages/workspace/BillingPage';
import SettingsPage from '../pages/workspace/SettingsPage';
import ProfilePage from '../pages/workspace/ProfilePage';

// Super Admin Pages
import SuperAdminDashboardPage from '../pages/admin/SuperAdminDashboardPage';
import SuperAdminOrgsPage from '../pages/admin/SuperAdminOrgsPage';
import SuperAdminPlansPage from '../pages/admin/SuperAdminPlansPage';
import SuperAdminRevenuePage from '../pages/admin/SuperAdminRevenuePage';
import SuperAdminAuditPage from '../pages/admin/SuperAdminAuditPage';

const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return <div className="h-screen bg-gray-950 flex items-center justify-center text-gray-400">Loading TEAMFLOW...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return children;
};

export default function AppRoutes() {
  return (
    <Routes>
      {/* Public Pages */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/pricing" element={<PricingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />

      {/* Organization Workspace Routes */}
      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/projects" element={<ProjectsPage />} />
        <Route path="/tasks" element={<TasksPage />} />
        <Route path="/team" element={<TeamPage />} />
        <Route path="/usage" element={<UsagePage />} />
        <Route path="/billing" element={<BillingPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/profile" element={<ProfilePage />} />
      </Route>

      {/* Super Admin Control Plane */}
      <Route
        element={
          <ProtectedRoute>
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/admin/platform" element={<SuperAdminDashboardPage />} />
        <Route path="/admin/organizations" element={<SuperAdminOrgsPage />} />
        <Route path="/admin/plans" element={<SuperAdminPlansPage />} />
        <Route path="/admin/revenue" element={<SuperAdminRevenuePage />} />
        <Route path="/admin/audit" element={<SuperAdminAuditPage />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
