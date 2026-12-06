import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  GitCompare,
  Files,
  SpellCheck,
  RefreshCw,
  ScanEye,
  Wand2,
  ArrowRight,
  ShieldCheck,
  Zap,
  Cpu,
  Binary,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Award,
  Sparkles,
} from 'lucide-react';

const tools = [
  {
    name: 'Document Similarity',
    path: '/similarity-check',
    badge: 'DAA Capstone Core',
    icon: GitCompare,
    desc: 'Exact Character & Token LCS, Levenshtein Edit Distance, Jaccard overlap, and DP matrix visualization.',
    highlight: 'O(mn) Dynamic Programming',
  },
  {
    name: 'Plagiarism Checker',
    path: '/plagiarism-check',
    badge: 'Comparison Engine',
    icon: Files,
    desc: 'Side-by-side document overlap detection with verbatim and paraphrased sequence highlighting.',
    highlight: 'Document-to-Document Overlap',
  },
  {
    name: 'Grammar Checker',
    path: '/grammar-check',
    badge: 'Lexical Proofreader',
    icon: SpellCheck,
    desc: 'Deep orthographic, grammatical, punctuation, and stylistic rule-based engine with instant fixes.',
    highlight: 'Comprehensive English Rules',
  },
  {
    name: 'Paraphraser Tool',
    path: '/paraphraser',
    badge: 'Multi-Tone Rewriting',
    icon: RefreshCw,
    desc: 'Rewrite text across Standard, Fluency, Formal, Simple, and Creative tones while preserving facts.',
    highlight: '5 Distinct Tone Modes',
  },
  {
    name: 'AI Writing Detector',
    path: '/ai-detector',
    badge: 'Statistical Heuristics',
    icon: ScanEye,
    desc: 'Analyze sentence-level predictability, perplexity index, and burstiness distributions honestly.',
    highlight: 'Sentence-Level Metrics',
  },
  {
    name: 'AI Humanizer',
    path: '/ai-humanizer',
    badge: 'Cadence Refinement',
    icon: Wand2,
    desc: 'Transform formulaic or robotic AI prose into natural, conversational, and rhythmic writing.',
    highlight: 'Natural Human Flow',
  },
];

const faqs = [
  {
    q: 'How does TextWise calculate Document Similarity?',
    a: 'TextWise implements classical Design and Analysis of Algorithms (DAA) paradigms in pure Python. It builds full 2D dynamic programming tables to calculate the exact Longest Common Subsequence (LCS) and Levenshtein Edit Distance in O(mn) time and space, augmented by word-token LCS and Jaccard token set intersection.'
  },
  {
    q: 'What is the maximum document size supported?',
    a: 'Every writing and similarity tool enforces a strict limit of 1,000 words per document (validated on both the client and server) to ensure rapid response times and optimal algorithmic efficiency.'
  },
  {
    q: 'Does TextWise store my sensitive documents?',
    a: 'By default, TextWise operates under a zero-document-retention policy. Text submitted for comparison or proofreading is processed in memory and discarded. Authenticated users may explicitly opt to save comparison records to their personal private history.'
  },
  {
    q: 'Can the plagiarism tool prove academic dishonesty?',
    a: 'No. TextWise performs mathematical document-to-document string comparison. High textual overlap indicates identical phrasing or quotation, but academic plagiarism requires editorial and context-specific human judgment.'
  },
  {
    q: 'What file formats can I upload?',
    a: 'TextWise provides native, safe extraction for plain text (.txt), Microsoft Word (.docx), and Adobe PDF (.pdf) documents up to 5MB in size.'
  }
];

export default function Home() {
  const [openFaq, setOpenFaq] = useState(null);

  const toggleFaq = (idx) => {
    setOpenFaq(openFaq === idx ? null : idx);
  };

  return (
    <div className="min-h-screen bg-[#F8FAF9]">
      
      {/* HERO SECTION */}
      <section className="relative overflow-hidden pt-16 pb-20 sm:pt-24 sm:pb-28">
        <div className="absolute inset-0 bg-[radial-gradient(#027E6F_1px,transparent_1px)] [background-size:24px_24px] opacity-10 pointer-events-none"></div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center relative z-10">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-emerald-50 border border-emerald-200 text-brand-800 text-xs sm:text-sm font-semibold mb-6 shadow-sm">
            <Sparkles className="w-4 h-4 text-brand-700" />
            <span>Introducing TextWise Platform — DAA Algorithms & AI Writing</span>
          </div>

          <h1 className="text-4xl sm:text-6xl lg:text-7xl font-extrabold text-ink tracking-tight leading-[1.1] max-w-4xl mx-auto">
            Write Better. <br className="hidden sm:inline" />
            <span className="text-brand-700">Compare Smarter.</span> <br />
            Communicate Clearly.
          </h1>

          <p className="mt-6 text-base sm:text-xl text-ink-muted max-w-2xl mx-auto leading-relaxed">
            The all-in-one suite combining high-precision Dynamic Programming similarity analysis, document plagiarism comparison, grammar proofreading, and adaptive writing tools.
          </p>

          <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              to="/similarity-check"
              className="w-full sm:w-auto px-8 py-3.5 rounded-2xl bg-brand-700 hover:bg-brand-800 text-white font-semibold text-base shadow-lg shadow-brand-700/25 transition-all hover:scale-105 flex items-center justify-center gap-2"
            >
              <GitCompare className="w-5 h-5" />
              <span>Compare Documents (DAA)</span>
            </Link>

            <Link
              to="/grammar-check"
              className="w-full sm:w-auto px-8 py-3.5 rounded-2xl bg-white hover:bg-gray-50 text-ink font-semibold text-base border border-gray-200 shadow-sm transition-all hover:border-brand-500 flex items-center justify-center gap-2"
            >
              <SpellCheck className="w-5 h-5 text-brand-700" />
              <span>Start Writing Free</span>
            </Link>
          </div>

          <div className="mt-12 flex items-center justify-center gap-8 text-xs text-ink-muted">
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-brand-600" />
              No credit card required
            </span>
            <span className="flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-brand-600" />
              Zero retention by default
            </span>
            <span className="flex items-center gap-1.5">
              <Cpu className="w-4 h-4 text-brand-600" />
              Real DP O(mn) Engine
            </span>
          </div>
        </div>
      </section>

      {/* SIX WORKING TOOLS GRID */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-xs font-bold uppercase tracking-widest text-brand-700 mb-2">
            Complete Suite
          </h2>
          <h3 className="text-3xl font-extrabold text-ink tracking-tight">
            Six Intelligent Writing & Comparison Tools
          </h3>
          <p className="text-sm text-ink-muted mt-2">
            Each tool is fully functional, supporting up to 1,000 words, file uploads, and downloadable reports.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {tools.map((tool) => {
            const Icon = tool.icon;
            return (
              <Link
                key={tool.path}
                to={tool.path}
                className="group bg-white rounded-3xl p-7 border border-gray-200/80 shadow-sm hover:shadow-card-hover hover:border-brand-300 transition-all duration-300 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center group-hover:bg-brand-700 group-hover:text-white transition-colors">
                      <Icon className="w-6 h-6" />
                    </div>
                    <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-emerald-50 text-brand-800 border border-emerald-100">
                      {tool.badge}
                    </span>
                  </div>

                  <h4 className="text-lg font-bold text-ink group-hover:text-brand-800 transition-colors">
                    {tool.name}
                  </h4>
                  <p className="text-xs text-ink-muted leading-relaxed mt-2">
                    {tool.desc}
                  </p>
                </div>

                <div className="mt-6 pt-4 border-t border-gray-100 flex items-center justify-between text-xs font-medium text-brand-700">
                  <span className="font-mono text-[11px] text-gray-400 group-hover:text-brand-600">
                    {tool.highlight}
                  </span>
                  <div className="flex items-center gap-1 group-hover:translate-x-1 transition-transform">
                    <span>Open Tool</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      {/* DAA ALGORITHMS OVERVIEW SECTION */}
      <section className="bg-emerald-950 text-white py-20 mt-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            
            <div className="space-y-6">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-900 border border-emerald-700 text-emerald-300 text-xs font-semibold">
                <Binary className="w-4 h-4" />
                <span>DAA Theoretical Foundation</span>
              </div>

              <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight leading-tight">
                Empirical Dynamic Programming in Action
              </h2>

              <p className="text-emerald-200 text-sm sm:text-base leading-relaxed">
                Unlike shallow heuristic tools, TextWise implements genuine Dynamic Programming algorithms from first principles. LCS and Levenshtein run in O(mn) time and space, computing an exact 2D cost matrix with backtrack path reconstruction.
              </p>

              <div className="space-y-3 pt-2">
                <div className="flex items-start gap-3">
                  <div className="p-1 rounded bg-emerald-800 text-emerald-300 mt-1">
                    <CheckCircle2 className="w-4 h-4" />
                  </div>
                  <div>
                    <strong className="text-sm text-white">LCS (Longest Common Subsequence):</strong>
                    <p className="text-xs text-emerald-300/80">
                      Identifies longest ordered sequence of characters or words present in both texts without requiring contiguity.
                    </p>
                  </div>
                </div>

                <div className="flex items-start gap-3">
                  <div className="p-1 rounded bg-emerald-800 text-emerald-300 mt-1">
                    <CheckCircle2 className="w-4 h-4" />
                  </div>
                  <div>
                    <strong className="text-sm text-white">Levenshtein Edit Distance:</strong>
                    <p className="text-xs text-emerald-300/80">
                      Determines minimum edit operations (insert, delete, substitute) to transform Document A into Document B.
                    </p>
                  </div>
                </div>

                <div className="flex items-start gap-3">
                  <div className="p-1 rounded bg-emerald-800 text-emerald-300 mt-1">
                    <CheckCircle2 className="w-4 h-4" />
                  </div>
                  <div>
                    <strong className="text-sm text-white">Jaccard Token Similarity:</strong>
                    <p className="text-xs text-emerald-300/80">
                      Computes set overlap coefficient |A ∩ B| / |A ∪ B| across word tokens and character n-grams.
                    </p>
                  </div>
                </div>
              </div>

              <div className="pt-4">
                <Link
                  to="/algorithm-analysis"
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-2xl bg-brand-500 hover:bg-brand-400 text-emerald-950 font-bold text-sm transition shadow-lg"
                >
                  <span>Explore Recurrence Relations & Benchmarks</span>
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            </div>

            {/* Matrix Visual Graphic */}
            <div className="bg-emerald-900/60 border border-emerald-800/80 rounded-3xl p-6 font-mono text-xs shadow-2xl">
              <div className="flex items-center justify-between pb-3 border-b border-emerald-800 mb-4 text-emerald-400">
                <span>DP Recurrence Matrix Sample</span>
                <span className="text-[11px] bg-emerald-800/60 px-2 py-0.5 rounded">O(m × n)</span>
              </div>

              <div className="text-emerald-300 space-y-2">
                <p className="text-white font-semibold">LCS Recurrence Relation:</p>
                <div className="p-3 rounded-xl bg-black/30 border border-emerald-800/60 text-emerald-200">
                  dp[i][j] = dp[i-1][j-1] + 1 &nbsp; if A[i-1] == B[j-1]<br />
                  dp[i][j] = max(dp[i-1][j], dp[i][j-1]) &nbsp; otherwise
                </div>

                <p className="text-white font-semibold pt-2">Levenshtein Recurrence Relation:</p>
                <div className="p-3 rounded-xl bg-black/30 border border-emerald-800/60 text-emerald-200">
                  dp[i][j] = 1 + min(delete, insert, substitute)
                </div>

                <p className="text-white font-semibold pt-2">Standard Similarity Formula:</p>
                <div className="p-3 rounded-xl bg-black/30 border border-emerald-800/60 text-emerald-200">
                  Similarity = 2 × LCS / (|A| + |B|) × 100%
                </div>
              </div>
            </div>

          </div>
        </div>
      </section>

      {/* HOW IT WORKS 3-STEP SECTION */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="text-center max-w-2xl mx-auto mb-16">
          <h2 className="text-xs font-bold uppercase tracking-widest text-brand-700 mb-2">
            Streamlined Workflow
          </h2>
          <h3 className="text-3xl font-extrabold text-ink tracking-tight">
            How TextWise Works
          </h3>
          <p className="text-sm text-ink-muted mt-2">
            Three simple steps from input to deep algorithmic analysis.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="bg-white rounded-3xl p-8 border border-gray-200 text-center relative shadow-sm">
            <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 font-bold text-lg flex items-center justify-center mx-auto mb-5">
              1
            </div>
            <h4 className="text-base font-bold text-ink mb-2">Paste or Upload</h4>
            <p className="text-xs text-ink-muted leading-relaxed">
              Type directly, paste text, or upload .txt, .docx, or .pdf files up to 1,000 words. Word counts update in real-time.
            </p>
          </div>

          <div className="bg-white rounded-3xl p-8 border border-gray-200 text-center relative shadow-sm">
            <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 font-bold text-lg flex items-center justify-center mx-auto mb-5">
              2
            </div>
            <h4 className="text-base font-bold text-ink mb-2">Algorithmic Execution</h4>
            <p className="text-xs text-ink-muted leading-relaxed">
              Select desired normalization filters. The Python FastAPI backend executes dynamic programming algorithms with nanosecond precision.
            </p>
          </div>

          <div className="bg-white rounded-3xl p-8 border border-gray-200 text-center relative shadow-sm">
            <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 font-bold text-lg flex items-center justify-center mx-auto mb-5">
              3
            </div>
            <h4 className="text-base font-bold text-ink mb-2">Inspect & Export</h4>
            <p className="text-xs text-ink-muted leading-relaxed">
              Review highlighted diffs, inspect the interactive DP matrix, apply grammatical suggestions, and export detailed JSON or text reports.
            </p>
          </div>
        </div>
      </section>

      {/* FAQS SECTION */}
      <section className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
        <div className="text-center mb-12">
          <h3 className="text-2xl sm:text-3xl font-extrabold text-ink tracking-tight">
            Frequently Asked Questions
          </h3>
          <p className="text-xs text-ink-muted mt-2">
            Answers to common questions about TextWise algorithms, privacy, and limits.
          </p>
        </div>

        <div className="space-y-3">
          {faqs.map((faq, idx) => (
            <div
              key={idx}
              className="bg-white rounded-2xl border border-gray-200 overflow-hidden shadow-subtle transition"
            >
              <button
                onClick={() => toggleFaq(idx)}
                className="w-full p-5 text-left flex items-center justify-between gap-4 font-semibold text-sm text-ink hover:text-brand-700 transition"
              >
                <span>{faq.q}</span>
                {openFaq === idx ? (
                  <ChevronUp className="w-4 h-4 text-brand-700 shrink-0" />
                ) : (
                  <ChevronDown className="w-4 h-4 text-gray-400 shrink-0" />
                )}
              </button>

              {openFaq === idx && (
                <div className="px-5 pb-5 text-xs text-ink-muted leading-relaxed border-t border-gray-100 pt-3">
                  {faq.a}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

    </div>
  );
}
