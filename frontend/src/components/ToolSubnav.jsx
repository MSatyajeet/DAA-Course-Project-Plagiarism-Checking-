import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  SpellCheck,
  Files,
  RefreshCw,
  ScanEye,
  Wand2,
  GitCompare,
} from 'lucide-react';

const tools = [
  {
    name: 'Grammar Check',
    path: '/grammar-check',
    icon: SpellCheck,
  },
  {
    name: 'Plagiarism Check',
    path: '/plagiarism-check',
    icon: Files,
  },
  {
    name: 'Paraphraser Tool',
    path: '/paraphraser',
    icon: RefreshCw,
  },
  {
    name: 'AI Detector',
    path: '/ai-detector',
    icon: ScanEye,
  },
  {
    name: 'AI Humanizer',
    path: '/ai-humanizer',
    icon: Wand2,
  },
  {
    name: 'Similarity Check',
    path: '/similarity-check',
    icon: GitCompare,
    badge: 'DAA Core',
  },
];

export default function ToolSubnav() {
  return (
    <div className="bg-white border-b border-gray-100 shadow-sm sticky top-16 z-30">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center space-x-1 sm:space-x-2 overflow-x-auto py-2.5 no-scrollbar">
          {tools.map((tool) => {
            const Icon = tool.icon;
            return (
              <NavLink
                key={tool.path}
                to={tool.path}
                className={({ isActive }) =>
                  `flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs sm:text-sm font-medium whitespace-nowrap transition-all duration-200 shrink-0 ${
                    isActive
                      ? 'bg-brand-700 text-white shadow-sm shadow-brand-700/25 font-semibold'
                      : 'text-ink-muted hover:text-ink hover:bg-gray-100/70'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon className={`w-4 h-4 ${isActive ? 'text-white' : 'text-brand-700'}`} />
                    <span>{tool.name}</span>
                    {tool.badge && (
                      <span
                        className={`text-[10px] px-1.5 py-0.2 rounded font-bold uppercase tracking-wider ${
                          isActive
                            ? 'bg-emerald-900/40 text-emerald-100'
                            : 'bg-emerald-50 text-brand-700 border border-brand-200'
                        }`}
                      >
                        {tool.badge}
                      </span>
                    )}
                  </>
                )}
              </NavLink>
            );
          })}
        </div>
      </div>
    </div>
  );
}
