import React from 'react';
import { Link } from 'react-router-dom';
import {
  Binary,
  Code2,
  Cpu,
  Layers,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
} from 'lucide-react';

export default function About() {
  return (
    <div className="min-h-screen bg-[#F8FAF9] py-12">
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
        
        {/* Hero */}
        <div className="text-center space-y-3">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-brand-700 text-xs font-semibold">
            <Binary className="w-3.5 h-3.5" />
            <span>Project Mission & Technical Scope</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-ink tracking-tight">
            About TextWise
          </h1>
          <p className="text-sm text-ink-muted max-w-2xl mx-auto">
            An all-in-one AI writing, plagiarism detection, and algorithmic document similarity platform built for the Design & Analysis of Algorithms (DAA) Capstone.
          </p>
        </div>

        {/* Mission Card */}
        <div className="bg-white rounded-3xl p-8 border border-gray-200 shadow-sm space-y-4">
          <h2 className="text-lg font-bold text-ink">Project Purpose</h2>
          <p className="text-xs sm:text-sm text-ink-muted leading-relaxed">
            TextWise bridges classical computer science algorithm design with modern writing workflows. While commercial writing assistants often treat algorithms as opaque black boxes, TextWise exposes the underlying mathematical mechanics: full Dynamic Programming cost matrices, exact recurrence relations, nanosecond execution benchmarking, and sequence alignment visualization.
          </p>
        </div>

        {/* Tech Stack Breakdown */}
        <div className="bg-white rounded-3xl p-8 border border-gray-200 shadow-sm space-y-6">
          <h2 className="text-lg font-bold text-ink flex items-center gap-2">
            <Code2 className="w-5 h-5 text-brand-700" />
            <span>Technology Stack</span>
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200">
              <strong className="text-sm font-bold text-ink block mb-1">Frontend</strong>
              <p className="text-ink-muted leading-relaxed">
                React 19 + Vite 8, Tailwind CSS with customized emerald palette, Recharts for dynamic benchmark curves, Lucide React icons, and React Router v6.
              </p>
            </div>

            <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200">
              <strong className="text-sm font-bold text-ink block mb-1">Backend</strong>
              <p className="text-ink-muted leading-relaxed">
                Python 3.13 with FastAPI framework, Uvicorn asynchronous server, Pydantic v2 data validation, and native bcrypt password hashing.
              </p>
            </div>

            <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200">
              <strong className="text-sm font-bold text-ink block mb-1">Algorithms (DAA Core)</strong>
              <p className="text-ink-muted leading-relaxed">
                Pure Python DP implementations of Character LCS, Word-Token LCS, Levenshtein Edit Distance with full traceback, and Jaccard token set intersection.
              </p>
            </div>

            <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200">
              <strong className="text-sm font-bold text-ink block mb-1">Database & Storage</strong>
              <p className="text-ink-muted leading-relaxed">
                SQLite with SQLAlchemy ORM. User authentication, password reset token single-use invalidation, and user-scoped comparison history.
              </p>
            </div>
          </div>
        </div>

        {/* Limitations & Ethical Disclaimer */}
        <div className="bg-white rounded-3xl p-8 border border-gray-200 shadow-sm space-y-4">
          <h2 className="text-lg font-bold text-ink flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-amber-600" />
            <span>Scope & Limitations</span>
          </h2>

          <ul className="space-y-2 text-xs sm:text-sm text-ink-muted leading-relaxed list-disc pl-5">
            <li>
              <strong>Document Size Limit:</strong> Every tool enforces a 1,000-word ceiling to maintain sub-second response times and prevent O(mn) memory expansion on massive texts.
            </li>
            <li>
              <strong>Plagiarism Verification:</strong> Comparison results reflect textual and grammatical sequence overlap between submitted files. They do not query external paywalled scientific journals.
            </li>
            <li>
              <strong>AI Detection Uncertainty:</strong> Detection heuristics rely on perplexity and burstiness distributions. Statistical metrics provide probabilistic patterns rather than empirical proof of authorship.
            </li>
          </ul>
        </div>

        {/* CTA */}
        <div className="text-center pt-4">
          <Link
            to="/similarity-check"
            className="inline-flex items-center gap-2 px-8 py-3.5 rounded-2xl bg-brand-700 hover:bg-brand-800 text-white font-semibold text-sm shadow-md shadow-brand-700/20 transition hover:scale-105"
          >
            <span>Launch Document Similarity Check</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

      </main>
    </div>
  );
}
