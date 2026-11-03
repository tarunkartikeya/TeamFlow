import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldCheck,
  Zap,
  Lock,
  BarChart3,
  Users2,
  Database,
  ArrowRight,
  CheckCircle2,
  Sparkles,
  Server,
  Layers
} from 'lucide-react';

export default function LandingPage() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 selection:bg-indigo-500 selection:text-white">
      {/* Navigation */}
      <header className="border-b border-gray-800/80 bg-gray-950/70 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3 cursor-pointer" onClick={() => navigate('/')}>
            <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-indigo-400 flex items-center justify-center shadow-lg shadow-indigo-500/25">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <span className="font-extrabold text-xl tracking-tight bg-gradient-to-r from-white via-gray-200 to-gray-400 bg-clip-text text-transparent">
              TEAMFLOW
            </span>
          </div>

          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-gray-400">
            <a href="#features" className="hover:text-white transition">Architecture</a>
            <a href="#security" className="hover:text-white transition">Security & RLS</a>
            <a href="/pricing" className="hover:text-white transition">Pricing</a>
          </nav>

          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate('/login')}
              className="px-4 py-2 text-sm font-medium text-gray-300 hover:text-white transition"
            >
              Sign In
            </button>
            <button
              onClick={() => navigate('/register')}
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold text-white shadow-lg shadow-indigo-600/25 transition"
            >
              Get Started Free
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative pt-24 pb-20 px-6 overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_80%_80%_at_50%_-20%,rgba(99,102,241,0.18),rgba(255,255,255,0))]" />
        
        <div className="max-w-5xl mx-auto text-center relative z-10 space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-xs font-semibold">
            <ShieldCheck className="h-4 w-4" />
            <span>PostgreSQL Row-Level Security & Metered SaaS Platform</span>
          </div>

          <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight text-white leading-tight">
            Enterprise collaboration with <br />
            <span className="bg-gradient-to-r from-indigo-400 via-purple-300 to-pink-400 bg-clip-text text-transparent">
              bulletproof tenant isolation.
            </span>
          </h1>

          <p className="max-w-2xl mx-auto text-lg text-gray-400 leading-relaxed">
            TEAMFLOW provides B2B SaaS organizations with multi-tenant workspace collaboration,
            atomic metered billing, project Kanban management, and database-level RLS protection.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-4">
            <button
              onClick={() => navigate('/register')}
              className="w-full sm:w-auto px-8 py-3.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-base shadow-xl shadow-indigo-600/30 flex items-center justify-center gap-2 transition"
            >
              <span>Launch Your Workspace</span>
              <ArrowRight className="h-5 w-5" />
            </button>
            <button
              onClick={() => navigate('/login')}
              className="w-full sm:w-auto px-8 py-3.5 rounded-xl bg-gray-900 hover:bg-gray-800 border border-gray-800 text-gray-200 font-semibold text-base transition"
            >
              Explore Live Demo
            </button>
          </div>
        </div>

        {/* Live Interface Preview Mockup */}
        <div className="max-w-6xl mx-auto mt-16 p-2 rounded-2xl bg-gradient-to-b from-gray-800 to-gray-950 border border-gray-800 shadow-2xl">
          <div className="bg-gray-950 rounded-xl p-6 border border-gray-800/80 space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-gray-800">
              <div className="flex items-center gap-2">
                <div className="h-3 w-3 rounded-full bg-rose-500/80" />
                <div className="h-3 w-3 rounded-full bg-amber-500/80" />
                <div className="h-3 w-3 rounded-full bg-emerald-500/80" />
                <span className="ml-2 text-xs font-mono text-gray-500">app.teamflow.io/acme-technologies</span>
              </div>
              <div className="text-xs text-indigo-400 font-medium">PostgreSQL RLS Active: tenant_id = 4f9c...</div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="p-4 rounded-lg bg-gray-900 border border-gray-800">
                <span className="text-xs text-gray-400 font-medium">Active Projects</span>
                <p className="text-2xl font-bold text-white mt-1">12</p>
                <span className="text-[10px] text-emerald-400">↑ 100% on schedule</span>
              </div>
              <div className="p-4 rounded-lg bg-gray-900 border border-gray-800">
                <span className="text-xs text-gray-400 font-medium">Team Members</span>
                <p className="text-2xl font-bold text-white mt-1">18 / 25</p>
                <span className="text-[10px] text-indigo-400">Pro Plan Quota</span>
              </div>
              <div className="p-4 rounded-lg bg-gray-900 border border-gray-800">
                <span className="text-xs text-gray-400 font-medium">Monthly API Consumption</span>
                <p className="text-2xl font-bold text-white mt-1">3,420</p>
                <span className="text-[10px] text-amber-400">34.2% quota consumed</span>
              </div>
              <div className="p-4 rounded-lg bg-gray-900 border border-gray-800">
                <span className="text-xs text-gray-400 font-medium">Current Plan</span>
                <p className="text-2xl font-bold text-white mt-1">Pro Tier</p>
                <span className="text-[10px] text-emerald-400">$49/month • Active</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Enterprise Pillars */}
      <section id="features" className="py-20 px-6 border-t border-gray-800/80 bg-gray-900/30">
        <div className="max-w-7xl mx-auto space-y-12">
          <div className="text-center max-w-2xl mx-auto space-y-3">
            <span className="text-xs font-semibold text-indigo-400 uppercase tracking-wider">Enterprise Architecture</span>
            <h2 className="text-3xl font-bold text-white">Engineered for absolute isolation and scale</h2>
            <p className="text-sm text-gray-400">
              Shared infrastructure with dedicated tenant security. Zero data leakage across multiple organizations.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-3 hover:border-indigo-500/40 transition">
              <div className="h-10 w-10 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
                <Database className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-bold text-white">PostgreSQL Row-Level Security</h3>
              <p className="text-xs text-gray-400 leading-relaxed">
                Hardware-enforced kernel policies filter queries by tenant context. Raw SQL or accidental ORM omissions can never access sibling data.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-3 hover:border-indigo-500/40 transition">
              <div className="h-10 w-10 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
                <Zap className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-bold text-white">Atomic Metered Billing</h3>
              <p className="text-xs text-gray-400 leading-relaxed">
                Strict concurrency control utilizing <code className="text-indigo-400">select_for_update()</code> prevents race conditions on API quota consumption.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-gray-900 border border-gray-800 space-y-3 hover:border-indigo-500/40 transition">
              <div className="h-10 w-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
                <Lock className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-bold text-white">Granular RBAC Authorization</h3>
              <p className="text-xs text-gray-400 leading-relaxed">
                Four distinct access tiers (Super Admin, Organization Owner, Admin, Member) enforced strictly on backend REST endpoints.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-800 py-12 px-6 text-center text-xs text-gray-500">
        <p>© 2026 TEAMFLOW SaaS. Complete Enterprise Multi-Tenant Solution.</p>
      </footer>
    </div>
  );
}
