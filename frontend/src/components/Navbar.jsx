import React, { useState, useRef, useEffect } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  FileText,
  ChevronDown,
  User,
  LogOut,
  History,
  Sparkles,
  BookOpen,
  Menu,
  X,
  Binary,
  Layers,
  CheckCircle,
  Copy,
  Cpu
} from 'lucide-react';

export default function Navbar() {
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();
  const [toolsOpen, setToolsOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const toolsRef = useRef(null);
  const userMenuRef = useRef(null);

  // Close dropdowns on outside click
  useEffect(() => {
    function handleClickOutside(e) {
      if (toolsRef.current && !toolsRef.current.contains(e.target)) {
        setToolsOpen(false);
      }
      if (userMenuRef.current && !userMenuRef.current.contains(e.target)) {
        setUserMenuOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleLogout = async () => {
    await logout();
    setUserMenuOpen(false);
    navigate('/');
  };

  const writingTools = [
    { name: 'Similarity Check (DAA)', path: '/similarity-check', desc: 'LCS, Levenshtein DP & Jaccard comparison', badge: 'DAA Core' },
    { name: 'Plagiarism Checker', path: '/plagiarism-check', desc: 'Document-to-document overlap & sequence match' },
    { name: 'Grammar Checker', path: '/grammar-check', desc: 'Spelling, grammar, punctuation & style' },
    { name: 'Paraphrasing Tool', path: '/paraphraser', desc: 'Rewrite text across multiple tone modes' },
    { name: 'AI Writing Detector', path: '/ai-detector', desc: 'Perplexity & burstiness pattern analysis' },
    { name: 'AI Humanizer', path: '/ai-humanizer', desc: 'Transform robotic prose to natural cadence' },
  ];

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur-md border-b border-gray-100 transition-all">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          
          {/* Logo & Brand */}
          <div className="flex items-center gap-8">
            <Link to="/" className="flex items-center gap-2.5 group">
              <div className="w-9 h-9 rounded-xl bg-brand-700 flex items-center justify-center text-white shadow-md shadow-brand-700/20 group-hover:scale-105 transition-transform duration-200">
                <span className="font-extrabold text-lg tracking-tight">T</span>
                <span className="text-emerald-300 font-bold text-xs -ml-0.5">W</span>
              </div>
              <div className="flex flex-col">
                <span className="font-bold text-xl tracking-tight text-ink font-sans flex items-center gap-1">
                  Text<span className="text-brand-700">Wise</span>
                </span>
                <span className="text-[10px] text-ink-muted -mt-1 font-medium tracking-wide">
                  Write & Compare
                </span>
              </div>
            </Link>

            {/* Desktop Navigation Links */}
            <nav className="hidden md:flex items-center gap-1 text-sm font-medium text-ink-muted">
              <NavLink
                to="/"
                className={({ isActive }) =>
                  `px-3 py-2 rounded-lg transition-colors ${
                    isActive ? 'text-brand-700 font-semibold bg-brand-50' : 'hover:text-ink hover:bg-gray-50'
                  }`
                }
              >
                Home
              </NavLink>

              {/* Writing Tools Dropdown */}
              <div className="relative" ref={toolsRef}>
                <button
                  onClick={() => setToolsOpen(!toolsOpen)}
                  className={`flex items-center gap-1.5 px-3 py-2 rounded-lg transition-colors ${
                    toolsOpen ? 'text-brand-700 bg-brand-50' : 'hover:text-ink hover:bg-gray-50'
                  }`}
                  aria-expanded={toolsOpen}
                >
                  <span>Writing Tools</span>
                  <ChevronDown className={`w-4 h-4 transition-transform duration-200 ${toolsOpen ? 'rotate-180 text-brand-700' : ''}`} />
                </button>

                {toolsOpen && (
                  <div className="absolute left-0 mt-2 w-80 rounded-2xl bg-white shadow-card-hover border border-gray-100 p-2 z-50 animate-in fade-in slide-in-from-top-2 duration-150">
                    <div className="px-3 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wider">
                      All Six Writing Tools
                    </div>
                    {writingTools.map((tool) => (
                      <Link
                        key={tool.path}
                        to={tool.path}
                        onClick={() => setToolsOpen(false)}
                        className="flex items-start gap-3 p-2.5 rounded-xl hover:bg-brand-50/70 transition-colors group"
                      >
                        <div className="mt-0.5 p-1.5 rounded-lg bg-gray-50 group-hover:bg-brand-100 text-brand-700 transition-colors">
                          <FileText className="w-4 h-4" />
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-medium text-ink group-hover:text-brand-800">
                              {tool.name}
                            </span>
                            {tool.badge && (
                              <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-brand-100 text-brand-800">
                                {tool.badge}
                              </span>
                            )}
                          </div>
                          <p className="text-xs text-ink-muted leading-tight mt-0.5">
                            {tool.desc}
                          </p>
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>

              <NavLink
                to="/algorithm-analysis"
                className={({ isActive }) =>
                  `px-3 py-2 rounded-lg transition-colors ${
                    isActive ? 'text-brand-700 font-semibold bg-brand-50' : 'hover:text-ink hover:bg-gray-50'
                  }`
                }
              >
                Algorithm Analysis
              </NavLink>

              <NavLink
                to="/history"
                className={({ isActive }) =>
                  `px-3 py-2 rounded-lg transition-colors ${
                    isActive ? 'text-brand-700 font-semibold bg-brand-50' : 'hover:text-ink hover:bg-gray-50'
                  }`
                }
              >
                History
              </NavLink>

              <NavLink
                to="/about"
                className={({ isActive }) =>
                  `px-3 py-2 rounded-lg transition-colors ${
                    isActive ? 'text-brand-700 font-semibold bg-brand-50' : 'hover:text-ink hover:bg-gray-50'
                  }`
                }
              >
                About
              </NavLink>
            </nav>
          </div>

          {/* Right Action / Auth Menu */}
          <div className="hidden md:flex items-center gap-3">
            {isAuthenticated ? (
              <div className="relative" ref={userMenuRef}>
                <button
                  onClick={() => setUserMenuOpen(!userMenuOpen)}
                  className="flex items-center gap-2.5 p-1.5 pr-3 rounded-full hover:bg-gray-50 border border-gray-200 transition"
                >
                  <div className="w-8 h-8 rounded-full bg-brand-700 text-white font-semibold text-xs flex items-center justify-center shadow-sm">
                    {user?.full_name?.charAt(0)?.toUpperCase() || 'U'}
                  </div>
                  <span className="text-sm font-medium text-ink max-w-[120px] truncate">
                    {user?.full_name?.split(' ')[0] || 'User'}
                  </span>
                  <ChevronDown className="w-3.5 h-3.5 text-gray-400" />
                </button>

                {userMenuOpen && (
                  <div className="absolute right-0 mt-2 w-56 rounded-2xl bg-white shadow-card-hover border border-gray-100 p-2 z-50">
                    <div className="px-3 py-2 border-b border-gray-100 mb-1">
                      <p className="text-xs text-gray-400">Signed in as</p>
                      <p className="text-sm font-semibold text-ink truncate">{user?.email}</p>
                    </div>

                    <Link
                      to="/profile"
                      onClick={() => setUserMenuOpen(false)}
                      className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-ink hover:bg-brand-50 hover:text-brand-800 transition"
                    >
                      <User className="w-4 h-4 text-brand-700" />
                      <span>Account Profile</span>
                    </Link>

                    <Link
                      to="/history"
                      onClick={() => setUserMenuOpen(false)}
                      className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-ink hover:bg-brand-50 hover:text-brand-800 transition"
                    >
                      <History className="w-4 h-4 text-brand-700" />
                      <span>Saved History</span>
                    </Link>

                    <div className="border-t border-gray-100 my-1"></div>

                    <button
                      onClick={handleLogout}
                      className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-rose-600 hover:bg-rose-50 transition text-left"
                    >
                      <LogOut className="w-4 h-4" />
                      <span>Sign Out</span>
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  to="/login"
                  className="px-4 py-2 text-sm font-medium text-ink hover:text-brand-700 transition"
                >
                  Log In
                </Link>
                <Link
                  to="/signup"
                  className="px-4 py-2 rounded-xl text-sm font-medium bg-brand-700 text-white hover:bg-brand-800 shadow-sm shadow-brand-700/20 transition-all hover:shadow"
                >
                  Sign Up Free
                </Link>
              </div>
            )}
          </div>

          {/* Mobile menu button */}
          <div className="md:hidden flex items-center">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-2 rounded-lg text-ink hover:bg-gray-100"
            >
              {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile menu dropdown */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b border-gray-200 bg-white px-4 pt-2 pb-6 space-y-3">
          <Link
            to="/"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-lg text-base font-medium text-ink hover:bg-brand-50"
          >
            Home
          </Link>
          <div className="px-3 py-1 text-xs font-semibold uppercase text-gray-400">
            Writing Tools
          </div>
          {writingTools.map((tool) => (
            <Link
              key={tool.path}
              to={tool.path}
              onClick={() => setMobileMenuOpen(false)}
              className="block px-4 py-1.5 text-sm text-ink-muted hover:text-brand-700"
            >
              • {tool.name}
            </Link>
          ))}
          <Link
            to="/algorithm-analysis"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-lg text-base font-medium text-ink hover:bg-brand-50"
          >
            Algorithm Analysis
          </Link>
          <Link
            to="/history"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-lg text-base font-medium text-ink hover:bg-brand-50"
          >
            History
          </Link>
          <Link
            to="/about"
            onClick={() => setMobileMenuOpen(false)}
            className="block px-3 py-2 rounded-lg text-base font-medium text-ink hover:bg-brand-50"
          >
            About
          </Link>

          <div className="border-t border-gray-100 pt-3">
            {isAuthenticated ? (
              <div className="space-y-2">
                <Link
                  to="/profile"
                  onClick={() => setMobileMenuOpen(false)}
                  className="block px-3 py-2 text-sm font-medium text-ink"
                >
                  My Profile ({user?.email})
                </Link>
                <button
                  onClick={() => {
                    handleLogout();
                    setMobileMenuOpen(false);
                  }}
                  className="block w-full text-left px-3 py-2 text-sm font-medium text-rose-600"
                >
                  Sign Out
                </button>
              </div>
            ) : (
              <div className="flex flex-col gap-2">
                <Link
                  to="/login"
                  onClick={() => setMobileMenuOpen(false)}
                  className="block w-full text-center py-2 text-sm font-medium text-ink border border-gray-200 rounded-lg"
                >
                  Log In
                </Link>
                <Link
                  to="/signup"
                  onClick={() => setMobileMenuOpen(false)}
                  className="block w-full text-center py-2 text-sm font-medium text-white bg-brand-700 rounded-lg"
                >
                  Sign Up
                </Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
