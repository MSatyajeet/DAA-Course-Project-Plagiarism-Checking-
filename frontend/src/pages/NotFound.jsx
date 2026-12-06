import React from 'react';
import { Link } from 'react-router-dom';
import { Home, ArrowLeft } from 'lucide-react';

export default function NotFound() {
  return (
    <div className="min-h-[75vh] flex items-center justify-center py-16 px-4 bg-[#F8FAF9] text-center">
      <div className="max-w-md w-full bg-white p-10 rounded-3xl border border-gray-200 shadow-card space-y-5">
        <div className="w-16 h-16 rounded-2xl bg-brand-50 text-brand-700 font-extrabold text-2xl flex items-center justify-center mx-auto">
          404
        </div>
        <h1 className="text-2xl font-bold text-ink">Page Not Found</h1>
        <p className="text-xs text-ink-muted leading-relaxed">
          The requested writing tool or route does not exist or may have been moved.
        </p>
        <div className="pt-2 flex items-center justify-center gap-3">
          <Link
            to="/"
            className="px-5 py-2.5 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-semibold shadow-sm transition flex items-center gap-1.5"
          >
            <Home className="w-4 h-4" />
            <span>Return Home</span>
          </Link>
          <Link
            to="/similarity-check"
            className="px-5 py-2.5 rounded-xl border border-gray-200 hover:bg-gray-50 text-ink text-xs font-semibold transition"
          >
            Open Similarity Check
          </Link>
        </div>
      </div>
    </div>
  );
}
