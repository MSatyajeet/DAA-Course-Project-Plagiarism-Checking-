import React from 'react';
import { Link } from 'react-router-dom';
import { Shield, Sparkles, Binary, Heart } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="bg-white border-t border-gray-100 mt-20 pt-14 pb-10 text-ink">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-10 mb-12">
          
          {/* Brand info */}
          <div className="space-y-4 md:col-span-1">
            <Link to="/" className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-xl bg-brand-700 flex items-center justify-center text-white font-bold text-sm">
                TW
              </div>
              <span className="font-bold text-xl tracking-tight">
                Text<span className="text-brand-700">Wise</span>
              </span>
            </Link>
            <p className="text-xs text-ink-muted leading-relaxed">
              Write Better. Compare Smarter. Communicate Clearly. The all-in-one AI writing and DAA document similarity platform.
            </p>
            <div className="flex items-center gap-2 text-xs text-brand-700 font-semibold bg-brand-50 px-3 py-1.5 rounded-lg border border-brand-100 w-fit">
              <Binary className="w-3.5 h-3.5" />
              <span>DAA Academic Capstone Project</span>
            </div>
          </div>

          {/* Writing Tools */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-gray-400 mb-3">
              Writing Tools
            </h4>
            <ul className="space-y-2 text-sm text-ink-muted">
              <li>
                <Link to="/similarity-check" className="hover:text-brand-700 transition">
                  Document Similarity (DAA)
                </Link>
              </li>
              <li>
                <Link to="/plagiarism-check" className="hover:text-brand-700 transition">
                  Plagiarism Checker
                </Link>
              </li>
              <li>
                <Link to="/grammar-check" className="hover:text-brand-700 transition">
                  Grammar Checker
                </Link>
              </li>
              <li>
                <Link to="/paraphraser" className="hover:text-brand-700 transition">
                  Paraphrasing Tool
                </Link>
              </li>
              <li>
                <Link to="/ai-detector" className="hover:text-brand-700 transition">
                  AI Writing Detector
                </Link>
              </li>
              <li>
                <Link to="/ai-humanizer" className="hover:text-brand-700 transition">
                  AI Humanizer
                </Link>
              </li>
            </ul>
          </div>

          {/* DAA Analysis & Project */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-gray-400 mb-3">
              Algorithms & Analysis
            </h4>
            <ul className="space-y-2 text-sm text-ink-muted">
              <li>
                <Link to="/algorithm-analysis" className="hover:text-brand-700 transition">
                  LCS Dynamic Programming
                </Link>
              </li>
              <li>
                <Link to="/algorithm-analysis" className="hover:text-brand-700 transition">
                  Levenshtein Edit Distance
                </Link>
              </li>
              <li>
                <Link to="/algorithm-analysis" className="hover:text-brand-700 transition">
                  Jaccard Similarity
                </Link>
              </li>
              <li>
                <Link to="/how-it-works" className="hover:text-brand-700 transition">
                  How It Works
                </Link>
              </li>
              <li>
                <Link to="/about" className="hover:text-brand-700 transition">
                  Tech Stack & Limitations
                </Link>
              </li>
            </ul>
          </div>

          {/* Platform & Account */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-gray-400 mb-3">
              Platform & Legal
            </h4>
            <ul className="space-y-2 text-sm text-ink-muted">
              <li>
                <Link to="/history" className="hover:text-brand-700 transition">
                  Comparison History
                </Link>
              </li>
              <li>
                <Link to="/profile" className="hover:text-brand-700 transition">
                  User Profile
                </Link>
              </li>
              <li>
                <Link to="/privacy" className="hover:text-brand-700 transition">
                  Privacy Policy & Data Security
                </Link>
              </li>
              <li>
                <Link to="/login" className="hover:text-brand-700 transition">
                  Account Sign In
                </Link>
              </li>
              <li>
                <Link to="/signup" className="hover:text-brand-700 transition">
                  Create Account
                </Link>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom bar */}
        <div className="border-t border-gray-100 pt-8 flex flex-col sm:flex-row items-center justify-between text-xs text-ink-muted gap-4">
          <p>© {new Date().getFullYear()} TextWise. All rights reserved. Zero document retention by default.</p>
          <div className="flex items-center gap-6">
            <Link to="/privacy" className="hover:text-brand-700 transition">
              Privacy
            </Link>
            <Link to="/about" className="hover:text-brand-700 transition">
              About
            </Link>
            <Link to="/how-it-works" className="hover:text-brand-700 transition">
              How It Works
            </Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
