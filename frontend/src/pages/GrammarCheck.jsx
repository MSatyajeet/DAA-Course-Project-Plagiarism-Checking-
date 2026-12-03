import React, { useState } from 'react';
import ToolSubnav from '../components/ToolSubnav';
import WordCounter, { countWords } from '../components/WordCounter';
import FileUploadModal from '../components/FileUploadModal';
import { useToast } from '../context/ToastContext';
import { api } from '../services/api';
import {
  SpellCheck,
  Check,
  CheckCheck,
  Copy,
  Download,
  RotateCcw,
  Sparkles,
  Upload,
  ArrowRight,
  Undo2,
  CheckCircle2,
  Clock,
  Sliders,
  BookOpen,
} from 'lucide-react';

const CATEGORY_META = {
  spelling: {
    label: 'Spelling',
    desc: 'Typos, misspellings & contractions',
    badge: 'bg-rose-100 text-rose-800',
    underline: 'bg-rose-100/80 border-b-2 border-rose-500 text-rose-950 hover:bg-rose-200/70',
    card: 'bg-rose-50/70 border-rose-100 text-rose-900',
    count: 'text-rose-800',
    sub: 'text-rose-600',
  },
  grammar: {
    label: 'Grammar',
    desc: 'Subject-verb, tense, articles & usage',
    badge: 'bg-amber-100 text-amber-800',
    underline: 'bg-amber-100/80 border-b-2 border-amber-500 text-amber-950 hover:bg-amber-200/70',
    card: 'bg-amber-50/70 border-amber-100 text-amber-900',
    count: 'text-amber-800',
    sub: 'text-amber-600',
  },
  punctuation: {
    label: 'Punctuation',
    desc: 'Commas, fragments & spacing',
    badge: 'bg-sky-100 text-sky-800',
    underline: 'bg-sky-100/80 border-b-2 border-sky-500 text-sky-950 hover:bg-sky-200/70',
    card: 'bg-sky-50/70 border-sky-100 text-sky-900',
    count: 'text-sky-800',
    sub: 'text-sky-600',
  },
  clarity: {
    label: 'Clarity',
    desc: 'Directness & readability flow',
    badge: 'bg-teal-100 text-teal-800',
    underline: 'bg-teal-100/80 border-b-2 border-teal-500 text-teal-950 hover:bg-teal-200/70',
    card: 'bg-teal-50/70 border-teal-100 text-teal-900',
    count: 'text-teal-800',
    sub: 'text-teal-600',
  },
  conciseness: {
    label: 'Conciseness',
    desc: 'Wordiness & redundant phrases',
    badge: 'bg-indigo-100 text-indigo-800',
    underline: 'bg-indigo-100/80 border-b-2 border-indigo-500 text-indigo-950 hover:bg-indigo-200/70',
    card: 'bg-indigo-50/70 border-indigo-100 text-indigo-900',
    count: 'text-indigo-800',
    sub: 'text-indigo-600',
  },
  style: {
    label: 'Style',
    desc: 'Tone & collocation polish',
    badge: 'bg-purple-100 text-purple-800',
    underline: 'bg-purple-100/80 border-b-2 border-purple-500 text-purple-950 hover:bg-purple-200/70',
    card: 'bg-purple-50/70 border-purple-100 text-purple-900',
    count: 'text-purple-800',
    sub: 'text-purple-600',
  },
};

const TONES = [
  { id: 'general', label: 'General' },
  { id: 'academic', label: 'Academic' },
  { id: 'professional', label: 'Professional' },
  { id: 'conversational', label: 'Conversational' },
];

export default function GrammarCheck() {
  const { addToast } = useToast();

  const [text, setText] = useState('');
  const [tone, setTone] = useState('general');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [undoStack, setUndoStack] = useState([]);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [activeCategoryFilter, setActiveCategoryFilter] = useState('all');
  const [selectedIssueId, setSelectedIssueId] = useState(null);

  const sampleText =
    `He go to college everyday. I has completed my assignment yesterday. ` +
    `She don't likes playing cricket. The informations are very useful. ` +
    `I am a student of engineering and i wants to become a software developer. ` +
    `Although he was tired. He completed his work. Their going to college tomorrow.`;

  const handleLoadSample = () => {
    setText(sampleText);
    setResult(null);
    setUndoStack([]);
    setSelectedIssueId(null);
    addToast('Sample text loaded with multi-category grammar & contextual errors', 'info');
  };

  const handleClear = () => {
    setText('');
    setResult(null);
    setUndoStack([]);
    setSelectedIssueId(null);
  };

  const handleCheckGrammar = async () => {
    if (!text.trim()) {
      addToast('Please enter or paste text to check.', 'error');
      return;
    }

    if (countWords(text) > 1000) {
      addToast('Word limit exceeded. Maximum 1,000 words allowed.', 'error');
      return;
    }

    setLoading(true);
    setSelectedIssueId(null);
    try {
      const data = await api.tools.checkGrammar(text, { tone });
      setResult(data);
      setUndoStack([]);
      if (data.total_issues === 0) {
        addToast('No issues detected! Your text looks clean.', 'success');
      } else {
        addToast(`Detected ${data.total_issues} writing issue(s) across categories.`, 'info');
      }
    } catch (err) {
      addToast(err.message || 'Grammar check failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const recomputeCategoryCounts = (issuesList) => {
    const counts = {
      spelling: 0,
      grammar: 0,
      punctuation: 0,
      clarity: 0,
      conciseness: 0,
      style: 0,
    };
    issuesList.forEach((iss) => {
      counts[iss.category] = (counts[iss.category] || 0) + 1;
    });
    return counts;
  };

  const rebuildCorrectedText = (currentText, issuesList) => {
    let parts = [];
    let cursor = 0;
    const sorted = [...issuesList].sort((a, b) => a.offset - b.offset);
    for (const iss of sorted) {
      if (iss.offset < cursor) continue;
      parts.push(currentText.slice(cursor, iss.offset));
      parts.push(iss.replacements?.[0] ?? iss.flagged_text);
      cursor = iss.offset + iss.length;
    }
    parts.push(currentText.slice(cursor));
    return parts.join('').replace(/ {2,}/g, ' ');
  };

  const handleApplySingle = (issue, replacement) => {
    if (!result) return;
    // Save undo snapshot
    setUndoStack((prev) => [...prev, { text, result }]);

    const before = text.substring(0, issue.offset);
    const after = text.substring(issue.offset + issue.length);
    const newText = before + replacement + after;
    const delta = replacement.length - issue.length;

    // Update offsets for all subsequent issues so remaining buttons stay exact
    const updatedIssues = result.issues
      .filter((i) => i.id !== issue.id)
      .map((i) => (i.offset > issue.offset ? { ...i, offset: i.offset + delta } : i));

    setText(newText);
    setSelectedIssueId(null);
    setResult({
      ...result,
      issues: updatedIssues,
      total_issues: updatedIssues.length,
      issues_by_category: recomputeCategoryCounts(updatedIssues),
      corrected_text: rebuildCorrectedText(newText, updatedIssues),
    });
    addToast(`Applied: "${issue.flagged_text}" → "${replacement}"`, 'success');
  };

  const handleAcceptAll = () => {
    if (!result || !result.corrected_text) return;
    setUndoStack((prev) => [...prev, { text, result }]);
    setText(result.corrected_text);
    setSelectedIssueId(null);
    setResult({
      ...result,
      issues: [],
      total_issues: 0,
      issues_by_category: recomputeCategoryCounts([]),
    });
    addToast('All suggested corrections applied! You can Undo anytime.', 'success');
  };

  const handleUndo = () => {
    if (undoStack.length === 0) return;
    const previous = undoStack[undoStack.length - 1];
    setUndoStack((prev) => prev.slice(0, -1));
    setText(previous.text);
    setResult(previous.result);
    setSelectedIssueId(null);
    addToast('Reverted last correction.', 'info');
  };

  const handleCopyCorrected = () => {
    const textToCopy = result?.corrected_text || text;
    navigator.clipboard.writeText(textToCopy);
    addToast('Corrected text copied to clipboard', 'success');
  };

  const handleDownload = () => {
    const cats = result?.issues_by_category || {};
    const content = `TEXTWISE GRAMMAR & PROOFREADING REPORT
==========================================
Engine: ${result?.engine_used || 'TextWise'}
Tone Mode: ${tone}
Readability (Flesch): ${result?.readability_score ?? 'N/A'}

Original / Current Text:
${text}

Corrected Version:
${result?.corrected_text || text}

Issues Identified: ${result?.total_issues || 0}
- Spelling: ${cats.spelling || 0}
- Grammar: ${cats.grammar || 0}
- Punctuation: ${cats.punctuation || 0}
- Clarity: ${cats.clarity || 0}
- Conciseness: ${cats.conciseness || 0}
- Style: ${cats.style || 0}
`;
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `TextWise-Grammar-Check-${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
    addToast('Downloaded proofreading report', 'success');
  };

  const filteredIssues =
    result?.issues.filter((iss) => activeCategoryFilter === 'all' || iss.category === activeCategoryFilter) || [];

  // Render inline interactive highlighted document based on current text + active issues
  const renderHighlightedDocument = () => {
    if (!result) return null;
    if (!result.issues || result.issues.length === 0) {
      return <p className="text-sm text-ink leading-relaxed whitespace-pre-wrap">{text}</p>;
    }
    const sorted = [...result.issues].sort((a, b) => a.offset - b.offset);
    const nodes = [];
    let cursor = 0;

    sorted.forEach((iss) => {
      if (iss.offset < cursor || iss.offset + iss.length > text.length) return;
      if (iss.offset > cursor) {
        nodes.push(<span key={`txt-${cursor}`}>{text.slice(cursor, iss.offset)}</span>);
      }
      const meta = CATEGORY_META[iss.category] || CATEGORY_META.grammar;
      const isSelected = selectedIssueId === iss.id;
      nodes.push(
        <button
          key={iss.id}
          type="button"
          onClick={() => {
            setSelectedIssueId(iss.id);
            setActiveCategoryFilter('all');
          }}
          title={`${meta.label}: ${iss.message}`}
          className={`px-0.5 rounded-t cursor-pointer transition-all inline text-left ${meta.underline} ${
            isSelected ? 'ring-2 ring-brand-700 font-semibold' : ''
          }`}
        >
          {text.slice(iss.offset, iss.offset + iss.length)}
        </button>
      );
      cursor = iss.offset + iss.length;
    });

    if (cursor < text.length) {
      nodes.push(<span key={`txt-end`}>{text.slice(cursor)}</span>);
    }

    return <div className="text-sm text-ink leading-relaxed whitespace-pre-wrap">{nodes}</div>;
  };

  return (
    <div className="min-h-screen bg-[#F8FAF9]">
      <ToolSubnav />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center max-w-3xl mx-auto mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-brand-700 text-xs font-semibold mb-3">
            <SpellCheck className="w-3.5 h-3.5" />
            <span>Context-Aware NLP & Rule Grammar Engine</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-ink tracking-tight">
            Grammar Checker
          </h1>
          <p className="text-sm sm:text-base text-ink-muted mt-2">
            Detect contextual grammar, subject-verb agreement, tense conflicts, fragments, punctuation, clarity, and conciseness issues with one-click fixes and Undo support.
          </p>
        </div>

        {/* Editor Container */}
        <div className="bg-white rounded-3xl border border-gray-200/90 shadow-editor overflow-hidden">
          {/* Top Toolbar */}
          <div className="px-6 py-3.5 bg-gray-50/80 border-b border-gray-100 flex flex-wrap items-center justify-between gap-4 text-xs">
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => setUploadOpen(true)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-white text-ink font-medium transition"
              >
                <Upload className="w-3.5 h-3.5 text-brand-700" />
                <span>Upload Doc</span>
              </button>
              <button
                type="button"
                onClick={handleLoadSample}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-brand-700 hover:bg-brand-50 font-medium transition"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>Try Sample Text</span>
              </button>

              <div className="flex items-center gap-1.5 pl-2 border-l border-gray-200">
                <Sliders className="w-3.5 h-3.5 text-gray-400" />
                <span className="text-ink-muted font-medium">Tone:</span>
                <select
                  value={tone}
                  onChange={(e) => setTone(e.target.value)}
                  className="bg-white border border-gray-200 rounded-lg px-2 py-1 text-xs font-medium text-ink focus:outline-none focus:border-brand-600"
                >
                  {TONES.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {undoStack.length > 0 && (
                <button
                  type="button"
                  onClick={handleUndo}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-amber-200 bg-amber-50 text-amber-900 hover:bg-amber-100 font-medium transition"
                >
                  <Undo2 className="w-3.5 h-3.5" />
                  <span>Undo ({undoStack.length})</span>
                </button>
              )}
              <button
                type="button"
                onClick={handleClear}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-gray-500 hover:text-rose-600 hover:bg-rose-50 font-medium transition"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Clear Text</span>
              </button>
            </div>
          </div>

          {/* Text Area */}
          <div className="p-6">
            <textarea
              value={text}
              onChange={(e) => {
                setText(e.target.value);
                if (result) {
                  setResult(null);
                  setSelectedIssueId(null);
                }
              }}
              placeholder="Paste or type text here to check grammar, spelling, punctuation, clarity, and conciseness (up to 1,000 words)..."
              rows={9}
              className="w-full resize-none border-none focus:ring-0 p-0 text-sm sm:text-base text-ink placeholder:text-gray-400 leading-relaxed font-sans focus:outline-none"
            />
          </div>

          {/* Action Bottom Bar */}
          <div className="px-6 py-4 bg-gray-50/90 border-t border-gray-100 flex flex-col sm:flex-row items-center justify-between gap-4">
            <WordCounter text={text} maxWords={1000} />

            <button
              onClick={handleCheckGrammar}
              disabled={loading || !text.trim() || countWords(text) > 1000}
              className="w-full sm:w-auto px-8 py-3 rounded-2xl bg-brand-700 hover:bg-brand-800 text-white font-semibold text-sm shadow-md shadow-brand-700/20 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Running Hybrid NLP Analysis...</span>
                </>
              ) : (
                <>
                  <SpellCheck className="w-4 h-4" />
                  <span>Check Grammar</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* RESULTS & SUGGESTIONS */}
        {result && (
          <div className="mt-10 grid grid-cols-1 lg:grid-cols-3 gap-8 animate-in fade-in slide-in-from-bottom-4 duration-300">
            {/* Left 2 Cols: Interactive Highlighted Text, Preview & Findings */}
            <div className="lg:col-span-2 space-y-6">
              {/* Interactive Highlighted Issues View */}
              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-3 border-b border-gray-100 pb-3">
                  <div className="flex items-center gap-2">
                    <BookOpen className="w-5 h-5 text-brand-700" />
                    <h3 className="font-bold text-sm text-ink">
                      Interactive Inline Review
                    </h3>
                  </div>
                  <span className="text-[11px] text-ink-muted">
                    Click any underlined issue to inspect & apply fixes
                  </span>
                </div>
                <div className="p-4 rounded-2xl bg-gray-50/70 border border-gray-100 min-h-[110px]">
                  {renderHighlightedDocument()}
                </div>
              </div>

              {/* Corrected Text Panel */}
              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-3 border-b border-gray-100 pb-3">
                  <div className="flex items-center gap-2">
                    <CheckCheck className="w-5 h-5 text-brand-700" />
                    <h3 className="font-bold text-sm text-ink">Corrected Document Preview</h3>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {undoStack.length > 0 && (
                      <button
                        onClick={handleUndo}
                        className="px-3 py-1.5 rounded-xl border border-amber-200 bg-amber-50 text-amber-900 hover:bg-amber-100 text-xs font-semibold transition flex items-center gap-1"
                      >
                        <Undo2 className="w-3.5 h-3.5" />
                        <span>Undo</span>
                      </button>
                    )}
                    {result.total_issues > 0 && (
                      <button
                        onClick={handleAcceptAll}
                        className="px-3.5 py-1.5 rounded-xl bg-brand-50 text-brand-800 hover:bg-brand-100 text-xs font-semibold transition"
                      >
                        Accept All ({result.total_issues})
                      </button>
                    )}
                    <button
                      onClick={handleCopyCorrected}
                      className="px-3.5 py-1.5 rounded-xl border border-gray-200 hover:bg-gray-50 text-ink text-xs font-semibold transition flex items-center gap-1.5"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      <span>Copy</span>
                    </button>
                    <button
                      onClick={handleDownload}
                      className="px-3.5 py-1.5 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-semibold transition flex items-center gap-1.5"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Download</span>
                    </button>
                  </div>
                </div>

                <div className="p-4 rounded-2xl bg-emerald-50/30 border border-emerald-100 text-sm text-ink leading-relaxed font-sans min-h-[110px] whitespace-pre-wrap">
                  {result.corrected_text}
                </div>
              </div>

              {/* Filter Tabs & Individual Issues */}
              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
                  <h3 className="font-bold text-sm text-ink">
                    Detected Writing Issues ({filteredIssues.length})
                  </h3>

                  {/* Filter Pills */}
                  <div className="flex flex-wrap items-center gap-1.5 text-xs">
                    {['all', 'spelling', 'grammar', 'punctuation', 'clarity', 'conciseness', 'style'].map((cat) => (
                      <button
                        key={cat}
                        onClick={() => setActiveCategoryFilter(cat)}
                        className={`px-3 py-1 rounded-lg capitalize font-medium transition ${
                          activeCategoryFilter === cat
                            ? 'bg-brand-700 text-white font-semibold'
                            : 'text-gray-500 hover:bg-gray-100'
                        }`}
                      >
                        {cat} {cat !== 'all' && `(${result.issues_by_category[cat] || 0})`}
                      </button>
                    ))}
                  </div>
                </div>

                {filteredIssues.length === 0 ? (
                  <div className="py-8 text-center text-sm text-gray-400">
                    <CheckCircle2 className="w-8 h-8 text-brand-600 mx-auto mb-2" />
                    No issues in this category. Your text conforms to standard English guidelines!
                  </div>
                ) : (
                  <div className="space-y-3">
                    {filteredIssues.map((issue) => {
                      const meta = CATEGORY_META[issue.category] || CATEGORY_META.grammar;
                      const isSelected = selectedIssueId === issue.id;
                      const primaryRep = issue.replacements?.[0] ?? '';

                      return (
                        <div
                          key={issue.id}
                          onClick={() => setSelectedIssueId(issue.id)}
                          className={`p-4 rounded-2xl border transition-all shadow-subtle ${
                            isSelected
                              ? 'border-brand-600 bg-brand-50/20 ring-1 ring-brand-500'
                              : 'border-gray-100 bg-white hover:border-brand-200'
                          }`}
                        >
                          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                            <div className="space-y-1.5 flex-1">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${meta.badge}`}>
                                  {issue.category}
                                </span>
                                <span className="font-mono text-xs font-semibold text-rose-700 line-through">
                                  {issue.flagged_text}
                                </span>
                                <ArrowRight className="w-3.5 h-3.5 text-gray-400" />
                                <span className="font-mono text-xs font-bold text-brand-800 bg-brand-50 px-1.5 py-0.5 rounded">
                                  {primaryRep || '(remove)'}
                                </span>
                                {issue.confidence && (
                                  <span className="text-[10px] font-medium text-gray-400 ml-auto">
                                    {Math.round(issue.confidence * 100)}% confidence • {issue.severity}
                                  </span>
                                )}
                              </div>
                              <p className="text-xs text-ink font-medium">{issue.message}</p>
                              {issue.reason && (
                                <p className="text-[11px] text-ink-muted">
                                  <strong>Reason:</strong> {issue.reason}
                                </p>
                              )}
                              {issue.explanation && issue.explanation !== issue.message && (
                                <p className="text-[11px] text-gray-400">{issue.explanation}</p>
                              )}

                              {/* Alternative Suggestions */}
                              {issue.replacements && issue.replacements.length > 1 && (
                                <div className="flex flex-wrap items-center gap-1.5 pt-1">
                                  <span className="text-[10px] text-gray-400 font-semibold">Alternatives:</span>
                                  {issue.replacements.slice(1, 4).map((alt, idx) => (
                                    <button
                                      key={idx}
                                      type="button"
                                      onClick={(e) => {
                                        e.stopPropagation();
                                        handleApplySingle(issue, alt);
                                      }}
                                      className="px-2 py-0.5 rounded-lg bg-gray-100 hover:bg-brand-100 text-ink hover:text-brand-900 font-mono text-[11px] transition"
                                    >
                                      {alt}
                                    </button>
                                  ))}
                                </div>
                              )}
                            </div>

                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleApplySingle(issue, primaryRep);
                              }}
                              className="px-3 py-1.5 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-semibold transition shrink-0 flex items-center gap-1 shadow-sm self-start"
                            >
                              <Check className="w-3.5 h-3.5" />
                              <span>Apply</span>
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            {/* Right Col: Category Breakdown Stats */}
            <div className="space-y-6">
              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <h4 className="font-bold text-sm text-ink mb-4">Quality Breakdown</h4>

                <div className="space-y-2.5">
                  {Object.entries(CATEGORY_META).map(([key, meta]) => (
                    <div
                      key={key}
                      className={`p-3 rounded-xl border flex items-center justify-between ${meta.card}`}
                    >
                      <div>
                        <p className="text-xs font-semibold">{meta.label}</p>
                        <p className={`text-[11px] ${meta.sub}`}>{meta.desc}</p>
                      </div>
                      <span className={`text-lg font-bold ${meta.count}`}>
                        {result.issues_by_category?.[key] || 0}
                      </span>
                    </div>
                  ))}
                </div>

                <div className="mt-6 pt-4 border-t border-gray-100 space-y-2 text-xs text-ink-muted">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-ink">Readability (Flesch):</span>
                    <span className="font-mono font-bold text-brand-800">
                      {result.readability_score !== null && result.readability_score !== undefined
                        ? `${result.readability_score}/100`
                        : 'N/A'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-ink flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5 text-brand-700" />
                      Execution Time:
                    </span>
                    <span className="font-mono">{result.execution_time_ms} ms</span>
                  </div>
                  <div className="pt-1">
                    <span className="font-semibold text-ink block mb-0.5">Engine:</span>
                    <span className="text-[11px] leading-snug block">{result.engine_used}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      <FileUploadModal
        isOpen={uploadOpen}
        title="Upload Document for Grammar Check"
        onClose={() => setUploadOpen(false)}
        onTextExtracted={(extractedText) => {
          setText(extractedText);
          setResult(null);
          setUndoStack([]);
          setSelectedIssueId(null);
        }}
      />
    </div>
  );
}
