import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Check, Sparkles, ArrowRight } from 'lucide-react';

export default function PricingPage() {
  const [annual, setAnnual] = useState(false);
  const navigate = useNavigate();

  const plans = [
    {
      name: 'Free Plan',
      price: '$0',
      description: 'Ideal for small bootstrap teams and technical evaluations.',
      features: [
        'Up to 5 team members',
        '1,000 metered API requests/month',
        '1 GB secure workspace storage',
        'Basic 7-day analytics',
        'PostgreSQL Row-Level Security',
        'Community Discord Support',
      ],
      buttonText: 'Start for Free',
      popular: false,
    },
    {
      name: 'Pro Plan',
      price: annual ? '$39' : '$49',
      period: '/month',
      description: 'Built for high-velocity teams requiring scalable collaboration.',
      features: [
        'Up to 25 team members',
        '10,000 metered API requests/month',
        '10 GB high-speed storage',
        'Interactive 30-day usage analytics',
        'Unlimited projects & Kanban tasks',
        'Downloadable PDF & CSV invoices',
        'Priority 24/7 Email & Chat support',
      ],
      buttonText: 'Upgrade to Pro',
      popular: true,
    },
    {
      name: 'Enterprise Plan',
      price: annual ? '$159' : '$199',
      period: '/month',
      description: 'For established organizations needing custom governance and maximum throughput.',
      features: [
        'Up to 100 team members',
        '100,000 metered API requests/month',
        '100 GB dedicated enterprise storage',
        'Real-time audit log telemetry',
        'SAML SSO & Custom Domain ready',
        'Dedicated Customer Success Manager',
        '99.99% Uptime SLA Guarantee',
      ],
      buttonText: 'Contact Enterprise',
      popular: false,
    },
  ];

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 selection:bg-indigo-500 selection:text-white py-16 px-6">
      <div className="max-w-6xl mx-auto space-y-12">
        <div className="text-center space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-xs font-semibold">
            Transparent Subscription Tiers
          </div>
          <h1 className="text-4xl md:text-5xl font-extrabold text-white">
            Predictable plans that scale with your team
          </h1>
          <p className="text-gray-400 max-w-xl mx-auto text-sm">
            All plans include PostgreSQL kernel isolation, JWT session tokens, and automated invoice delivery.
          </p>

          {/* Toggle */}
          <div className="flex items-center justify-center gap-3 pt-4">
            <span className={`text-xs font-medium ${!annual ? 'text-white' : 'text-gray-500'}`}>Monthly</span>
            <button
              onClick={() => setAnnual(!annual)}
              className="w-12 h-6 rounded-full bg-gray-800 p-1 relative transition"
            >
              <div className={`h-4 w-4 rounded-full bg-indigo-500 transition-transform ${annual ? 'translate-x-6' : ''}`} />
            </button>
            <span className={`text-xs font-medium ${annual ? 'text-white' : 'text-gray-500'}`}>
              Annual <span className="text-emerald-400 text-[10px] font-bold">(Save 20%)</span>
            </span>
          </div>
        </div>

        {/* Pricing Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {plans.map((p) => (
            <div
              key={p.name}
              className={`rounded-2xl p-8 border flex flex-col justify-between transition-all relative ${
                p.popular
                  ? 'bg-gray-900 border-indigo-500 shadow-2xl shadow-indigo-500/10'
                  : 'bg-gray-900/60 border-gray-800 hover:border-gray-700'
              }`}
            >
              {p.popular && (
                <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-1 rounded-full bg-indigo-600 text-white text-[10px] font-bold uppercase tracking-wider shadow">
                  Most Popular
                </div>
              )}

              <div className="space-y-6">
                <div>
                  <h3 className="text-xl font-bold text-white">{p.name}</h3>
                  <p className="text-xs text-gray-400 mt-1">{p.description}</p>
                </div>

                <div className="flex items-baseline gap-1">
                  <span className="text-4xl font-extrabold text-white">{p.price}</span>
                  {p.period && <span className="text-xs text-gray-500">{p.period}</span>}
                </div>

                <ul className="space-y-3 pt-4 border-t border-gray-800 text-xs">
                  {p.features.map((feat) => (
                    <li key={feat} className="flex items-center gap-2.5 text-gray-300">
                      <Check className="h-4 w-4 text-emerald-400 shrink-0" />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <button
                onClick={() => navigate('/register')}
                className={`mt-8 w-full py-3 rounded-xl font-semibold text-xs transition ${
                  p.popular
                    ? 'bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg shadow-indigo-600/30'
                    : 'bg-gray-800 hover:bg-gray-700 text-gray-200'
                }`}
              >
                {p.buttonText}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
