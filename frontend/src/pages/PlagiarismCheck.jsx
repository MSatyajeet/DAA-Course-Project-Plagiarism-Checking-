import React, { useState } from 'react';
import ToolSubnav from '../components/ToolSubnav';
import WordCounter, { countWords } from '../components/WordCounter';
import FileUploadModal from '../components/FileUploadModal';
import { useToast } from '../context/ToastContext';
import { api } from '../services/api';
import {
  Files,
  Search,
  Upload,
  RotateCcw,
  Sparkles,
  Copy,
  Download,
  AlertTriangle,
  CheckCircle2,
  Sliders,
  Globe,
  ExternalLink,
  Cpu,
  Link2,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Cell,
} from 'recharts';

const MATCH_STYLES = {
  exact: {
    label: 'Exact Match',
    pill: 'bg-emerald-100 text-emerald-900 border-emerald-300',
    span: 'bg-emerald-100/90 border-b-2 border-emerald-600 text-emerald-950 hover:bg-emerald-200/80',
    dot: 'bg-emerald-600',
  },
  partial: {
    label: 'Partial Match',
    pill: 'bg-amber-100 text-amber-900 border-amber-300',
    span: 'bg-amber-100/85 border-b-2 border-amber-500 text-amber-950 hover:bg-amber-200/80',
    dot: 'bg-amber-500',
  },
  semantic: {
    label: 'Paraphrased / Semantic',
    pill: 'bg-indigo-100 text-indigo-900 border-indigo-300',
    span: 'bg-indigo-100/85 border-b-2 border-indigo-500 text-indigo-950 hover:bg-indigo-200/80',
    dot: 'bg-indigo-500',
  },
  common_expression: {
    label: 'Common Expression',
    pill: 'bg-slate-100 text-slate-700 border-slate-300',
    span: 'bg-slate-100 border-b border-slate-400 text-slate-700',
    dot: 'bg-slate-400',
  },
  unique: {
    label: 'Unique Content',
    pill: 'bg-gray-100 text-gray-600 border-gray-200',
    span: 'text-ink',
    dot: 'bg-gray-300',
  },
};

export default function PlagiarismCheck() {
  const { addToast } = useToast();

  const [sourceDoc, setSourceDoc] = useState('');
  const [targetDoc, setTargetDoc] = useState('');
  const [sourceTitle, setSourceTitle] = useState('Source Document');
  const [targetTitle, setTargetTitle] = useState('Compared Document');

  const [caseSensitive, setCaseSensitive] = useState(false);
  const [normalizeWhitespace, setNormalizeWhitespace] = useState(true);
  const [checkPublicSources, setCheckPublicSources] = useState(false);
  const [saveToHistory, setSaveToHistory] = useState(true);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [uploadTarget, setUploadTarget] = useState(null);
  const [activePairId, setActivePairId] = useState(null);

  const sampleSource =
    `The quick development of artificial intelligence models has revolutionized human communication. ` +
    `In academic institutions, natural language processing algorithms assist students in drafting essays, structuring scientific research, and summarizing dense technical documentation. ` +
    `Dynamic programming provides exact alignment metrics for sequence analysis.`;

  const sampleTarget =
    `The rapid creation of artificial intelligence systems has transformed human interaction. ` +
    `In academic settings, natural language processing algorithms assist students in drafting essays, organizing scientific papers, and summarizing dense research documents. ` +
    `This manuscript also introduces an original evaluation checklist for classroom feedback.`;

  const handleLoadSample = () => {
    setSourceDoc(sampleSource);
    setTargetDoc(sampleTarget);
    setResult(null);
    setActivePairId(null);
    addToast('Sample source & target documents loaded', 'info');
  };

  const handleClear = () => {
    setSourceDoc('');
    setTargetDoc('');
    setResult(null);
    setActivePairId(null);
  };

  const handleCheck = async () => {
    if (!sourceDoc.trim() || !targetDoc.trim()) {
      addToast('Please enter text into both documents to run comparison.', 'error');
      return;
    }

    if (countWords(sourceDoc) > 1000 || countWords(targetDoc) > 1000) {
      addToast('Word limit exceeded. Maximum 1,000 words per document allowed.', 'error');
      return;
    }

    setLoading(true);
    setActivePairId(null);
    try {
      const data = await api.tools.checkPlagiarism({
        source_doc: sourceDoc,
        target_doc: targetDoc,
        source_title: sourceTitle,
        target_title: targetTitle,
        case_sensitive: caseSensitive,
        normalize_whitespace: normalizeWhitespace,
        check_public_sources: checkPublicSources,
        save_to_history: saveToHistory,
      });

      setResult(data);
      if (data.sentence_matches && data.sentence_matches.length > 0) {
        setActivePairId(data.sentence_matches[0].pair_id);
      }
      addToast('Hybrid plagiarism & semantic comparison finished', 'success');
    } catch (err) {
      addToast(err.message || 'Comparison failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleCopyReport = () => {
    if (!result) return;
    const txt = `=== TEXTWISE HYBRID PLAGIARISM & SIMILARITY REPORT ===
Mode: ${result.analysis_mode}
Overall Textual Similarity: ${result.similarity_percentage}%
- Exact Match: ${result.exact_matching_percentage}%
- Partial Match: ${result.partial_matching_percentage}%
- Semantic / Paraphrased: ${result.semantic_similarity_percentage}%
- Structural Similarity: ${result.structural_similarity_percentage}%
- Word Overlap (Jaccard): ${result.word_overlap_percentage}%
- TF-IDF Cosine: ${result.tfidf_cosine_percentage}%
- Character LCS (DAA): ${result.lcs_percentage}%
- Edit Similarity (DAA): ${result.edit_similarity_percentage}%
Matched Words: ${result.matched_word_count} | Unique Source: ${result.unique_source_percentage}% | Unique Target: ${result.unique_target_percentage}%
Execution Time: ${result.execution_time_ms} ms

${result.disclaimer}
`;
    navigator.clipboard.writeText(txt);
    addToast('Plagiarism report copied to clipboard', 'success');
  };

  const handleDownloadReport = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `TextWise-Plagiarism-Report-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
    addToast('Downloaded plagiarism report JSON', 'success');
  };

  const activePair =
    result?.sentence_matches?.find((m) => m.pair_id === activePairId) || null;

  const renderInteractiveSegments = (segments) => {
    if (!segments || segments.length === 0) {
      return <p className="text-xs text-gray-400 italic">No content.</p>;
    }
    return (
      <div className="text-sm leading-relaxed space-y-2">
        {segments.map((seg, idx) => {
          const mType = seg.match_type || 'unique';
          const style = MATCH_STYLES[mType] || MATCH_STYLES.unique;
          const isMatched = mType !== 'unique' && seg.pair_id;
          const isActive = activePairId && seg.pair_id === activePairId;

          if (!isMatched) {
            return (
              <span key={idx} className="text-ink mr-1.5">
                {seg.text}{' '}
              </span>
            );
          }

          return (
            <button
              key={idx}
              type="button"
              onClick={() => setActivePairId(seg.pair_id)}
              title={`${style.label} (${seg.similarity}%) — Click to inspect linked passage`}
              className={`inline text-left px-1.5 py-0.5 rounded-md mr-1.5 transition-all cursor-pointer ${
                style.span
              } ${isActive ? 'ring-2 ring-brand-700 shadow-sm font-medium' : ''}`}
            >
              {seg.text}
            </button>
          );
        })}
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-[#F8FAF9]">
      <ToolSubnav />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center max-w-3xl mx-auto mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-brand-700 text-xs font-semibold mb-3">
            <Files className="w-3.5 h-3.5" />
            <span>Hybrid DAA + TF-IDF + Semantic Plagiarism Analyzer</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-ink tracking-tight">
            Plagiarism Checker
          </h1>
          <p className="text-sm sm:text-base text-ink-muted mt-2">
            Detect exact verbatim overlap, partial shared phrasing, structural reordering, and paraphrased semantic similarity with linked passage highlighting.
          </p>
        </div>

        {/* Editor Container */}
        <div className="bg-white rounded-3xl border border-gray-200/90 shadow-editor overflow-hidden">
          {/* Options toolbar */}
          <div className="px-6 py-3.5 bg-gray-50/80 border-b border-gray-100 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-4 flex-wrap">
              <span className="font-semibold text-ink flex items-center gap-1.5">
                <Sliders className="w-3.5 h-3.5 text-brand-700" />
                Options:
              </span>

              <label className="flex items-center gap-1.5 cursor-pointer text-ink-muted hover:text-ink">
                <input
                  type="checkbox"
                  checked={caseSensitive}
                  onChange={(e) => setCaseSensitive(e.target.checked)}
                  className="rounded text-brand-700 focus:ring-brand-500"
                />
                <span>Case Sensitive</span>
              </label>

              <label className="flex items-center gap-1.5 cursor-pointer text-ink-muted hover:text-ink">
                <input
                  type="checkbox"
                  checked={normalizeWhitespace}
                  onChange={(e) => setNormalizeWhitespace(e.target.checked)}
                  className="rounded text-brand-700 focus:ring-brand-500"
                />
                <span>Normalize Whitespace</span>
              </label>

              <label className="flex items-center gap-1.5 cursor-pointer text-ink-muted hover:text-ink">
                <input
                  type="checkbox"
                  checked={checkPublicSources}
                  onChange={(e) => setCheckPublicSources(e.target.checked)}
                  className="rounded text-brand-700 focus:ring-brand-500"
                />
                <span>Public Source Lookup (Wikipedia & CrossRef)</span>
              </label>

              <label className="flex items-center gap-1.5 cursor-pointer text-ink-muted hover:text-ink">
                <input
                  type="checkbox"
                  checked={saveToHistory}
                  onChange={(e) => setSaveToHistory(e.target.checked)}
                  className="rounded text-brand-700 focus:ring-brand-500"
                />
                <span>Save to History</span>
              </label>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleLoadSample}
                className="px-3 py-1.5 rounded-lg text-brand-700 hover:bg-brand-50 font-medium transition flex items-center gap-1.5"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>Try Sample Documents</span>
              </button>
              <button
                type="button"
                onClick={handleClear}
                className="px-3 py-1.5 rounded-lg text-gray-500 hover:text-rose-600 hover:bg-rose-50 font-medium transition flex items-center gap-1.5"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Clear</span>
              </button>
            </div>
          </div>

          {/* Editors */}
          <div className="grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-gray-100">
            <div className="p-6 flex flex-col h-[360px]">
              <div className="flex items-center justify-between mb-2">
                <input
                  type="text"
                  value={sourceTitle}
                  onChange={(e) => setSourceTitle(e.target.value)}
                  className="font-bold text-sm text-ink hover:border-b border-gray-300 focus:outline-none focus:border-brand-600 bg-transparent"
                />
                <button
                  type="button"
                  onClick={() => setUploadTarget('source')}
                  className="flex items-center gap-1 text-xs text-brand-700 hover:text-brand-800 font-medium hover:bg-brand-50 px-2 py-1 rounded transition"
                >
                  <Upload className="w-3.5 h-3.5" />
                  <span>Upload</span>
                </button>
              </div>

              <textarea
                value={sourceDoc}
                onChange={(e) => setSourceDoc(e.target.value)}
                placeholder="Paste original source document here (max 1,000 words)..."
                className="w-full flex-1 resize-none border-none focus:ring-0 p-0 text-sm text-ink placeholder:text-gray-400 leading-relaxed font-sans focus:outline-none"
              />

              <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
                <WordCounter text={sourceDoc} maxWords={1000} />
              </div>
            </div>

            <div className="p-6 flex flex-col h-[360px]">
              <div className="flex items-center justify-between mb-2">
                <input
                  type="text"
                  value={targetTitle}
                  onChange={(e) => setTargetTitle(e.target.value)}
                  className="font-bold text-sm text-ink hover:border-b border-gray-300 focus:outline-none focus:border-brand-600 bg-transparent"
                />
                <button
                  type="button"
                  onClick={() => setUploadTarget('target')}
                  className="flex items-center gap-1 text-xs text-brand-700 hover:text-brand-800 font-medium hover:bg-brand-50 px-2 py-1 rounded transition"
                >
                  <Upload className="w-3.5 h-3.5" />
                  <span>Upload</span>
                </button>
              </div>

              <textarea
                value={targetDoc}
                onChange={(e) => setTargetDoc(e.target.value)}
                placeholder="Paste document to check against source (max 1,000 words)..."
                className="w-full flex-1 resize-none border-none focus:ring-0 p-0 text-sm text-ink placeholder:text-gray-400 leading-relaxed font-sans focus:outline-none"
              />

              <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
                <WordCounter text={targetDoc} maxWords={1000} />
              </div>
            </div>
          </div>

          {/* Action bar */}
          <div className="px-6 py-4 bg-gray-50/90 border-t border-gray-100 flex flex-col sm:flex-row items-center justify-between gap-4">
            <span className="text-xs text-ink-muted">
              {checkPublicSources
                ? 'Hybrid mode: compares both documents locally and checks Wikipedia/CrossRef for target excerpts.'
                : 'Document-to-document comparison mode (offline DAA + TF-IDF + WordNet semantic analysis).'}
            </span>

            <button
              onClick={handleCheck}
              disabled={loading || !sourceDoc.trim() || !targetDoc.trim() || countWords(sourceDoc) > 1000 || countWords(targetDoc) > 1000}
              className="w-full sm:w-auto px-8 py-3 rounded-2xl bg-brand-700 hover:bg-brand-800 text-white font-semibold text-sm shadow-md shadow-brand-700/20 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Analyzing Exact & Semantic Overlap...</span>
                </>
              ) : (
                <>
                  <Search className="w-4 h-4" />
                  <span>Check For Plagiarism</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* RESULTS */}
        {result && (
          <div className="mt-10 space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-300">
            {/* Score Banner + Granular Breakdown */}
            <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-card space-y-6">
              <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold uppercase tracking-wider text-gray-400">
                      Overall Textual Similarity
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-brand-800 border border-emerald-200 text-[10px] font-bold uppercase">
                      {result.analysis_mode === 'hybrid_with_public_lookup'
                        ? 'Doc-to-Doc + Public Lookup'
                        : 'Document-to-Document'}
                    </span>
                  </div>
                  <div className="flex items-baseline gap-3 mt-1">
                    <span className="text-4xl font-extrabold text-brand-800">
                      {result.similarity_percentage}%
                    </span>
                    <span className="text-sm font-semibold text-ink-muted">
                      ({result.matched_word_count} matched words • {result.execution_time_ms} ms)
                    </span>
                  </div>
                  <p className="text-xs text-ink-muted mt-1">
                    Unique in {sourceTitle}: <strong>{result.unique_source_percentage}%</strong> • Unique in {targetTitle}: <strong>{result.unique_target_percentage}%</strong>
                  </p>
                </div>

                <div className="flex items-center gap-3">
                  <button
                    onClick={handleCopyReport}
                    className="px-4 py-2 rounded-xl border border-gray-200 hover:bg-gray-50 text-ink text-xs font-semibold transition flex items-center gap-1.5"
                  >
                    <Copy className="w-3.5 h-3.5 text-gray-500" />
                    <span>Copy Report</span>
                  </button>
                  <button
                    onClick={handleDownloadReport}
                    className="px-4 py-2 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-semibold transition flex items-center gap-1.5 shadow-sm"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>Download JSON</span>
                  </button>
                </div>
              </div>

              {/* Disjoint Match Type KPI Cards */}
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 pt-4 border-t border-gray-100">
                <div className="p-3.5 rounded-2xl bg-emerald-50/70 border border-emerald-200">
                  <span className="text-[11px] font-semibold text-emerald-900 block">Exact Match</span>
                  <span className="text-xl font-extrabold text-emerald-800">{result.exact_matching_percentage}%</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-amber-50/70 border border-amber-200">
                  <span className="text-[11px] font-semibold text-amber-900 block">Partial Match</span>
                  <span className="text-xl font-extrabold text-amber-800">{result.partial_matching_percentage}%</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-indigo-50/70 border border-indigo-200">
                  <span className="text-[11px] font-semibold text-indigo-900 block">Semantic / Paraphrase</span>
                  <span className="text-xl font-extrabold text-indigo-800">{result.semantic_similarity_percentage}%</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200">
                  <span className="text-[11px] font-semibold text-ink block">Structural Order</span>
                  <span className="text-xl font-extrabold text-ink">{result.structural_similarity_percentage}%</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200">
                  <span className="text-[11px] font-semibold text-ink block">Word Overlap</span>
                  <span className="text-xl font-extrabold text-ink">{result.word_overlap_percentage}%</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200">
                  <span className="text-[11px] font-semibold text-ink block">TF-IDF Cosine</span>
                  <span className="text-xl font-extrabold text-ink">{result.tfidf_cosine_percentage}%</span>
                </div>
              </div>

              {/* Count Badges */}
              <div className="flex flex-wrap items-center gap-3 text-xs text-ink-muted">
                <span className="px-3 py-1 rounded-full bg-gray-100">
                  Matching Phrases: <strong className="text-ink">{result.matching_phrase_count}</strong>
                </span>
                <span className="px-3 py-1 rounded-full bg-gray-100">
                  Matching Sentences: <strong className="text-ink">{result.matching_sentence_count}</strong>
                </span>
                <span className="px-3 py-1 rounded-full bg-gray-100">
                  Matching Paragraphs: <strong className="text-ink">{result.matching_paragraph_count}</strong>
                </span>
                <span className="px-3 py-1 rounded-full bg-gray-100">
                  Common Expressions Filtered: <strong className="text-ink">{result.common_expression_count}</strong>
                </span>
                <span className="px-3 py-1 rounded-full bg-gray-100">
                  Char LCS (DAA): <strong className="text-ink">{result.lcs_percentage}%</strong>
                </span>
                <span className="px-3 py-1 rounded-full bg-gray-100">
                  Levenshtein Edit Sim: <strong className="text-ink">{result.edit_similarity_percentage}%</strong>
                </span>
              </div>

              {/* Disclaimer callout */}
              <div className="p-4 rounded-2xl bg-amber-50/80 border border-amber-200/80 text-amber-900 text-xs flex items-start gap-3">
                <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
                <div className="leading-relaxed">
                  <strong>Important Notice on Text Similarity vs. Plagiarism:</strong>
                  <p className="mt-0.5">{result.disclaimer}</p>
                  {result.external_source_status && (
                    <p className="mt-1 text-amber-800">{result.external_source_status}</p>
                  )}
                </div>
              </div>
            </div>

            {/* Color Legend & Active Linked Passage Pair Banner */}
            <div className="bg-white rounded-3xl border border-gray-200 p-5 shadow-sm space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h3 className="font-bold text-sm text-ink flex items-center gap-2">
                  <Link2 className="w-4 h-4 text-brand-700" />
                  <span>Interactive Passage Alignment (Click any highlighted sentence to inspect pair)</span>
                </h3>
                <div className="flex flex-wrap items-center gap-3 text-xs">
                  {Object.entries(MATCH_STYLES).map(([key, st]) => (
                    <span key={key} className="flex items-center gap-1.5">
                      <span className={`w-2.5 h-2.5 rounded-full ${st.dot}`} />
                      <span className="text-ink-muted">{st.label}</span>
                    </span>
                  ))}
                </div>
              </div>

              {activePair && (
                <div className="p-4 rounded-2xl bg-brand-50/50 border border-brand-200 text-xs space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className={`px-2.5 py-0.5 rounded-full border font-bold ${MATCH_STYLES[activePair.match_type]?.pill || ''}`}>
                      {MATCH_STYLES[activePair.match_type]?.label || activePair.match_type} • {activePair.similarity}% Match
                    </span>
                    <span className="text-ink-muted font-mono">
                      Lexical Overlap: {activePair.lexical_score}% • Exact LCS: {activePair.exact_score}% • Semantic: {activePair.semantic_score}%
                    </span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                    <div className="p-2.5 rounded-xl bg-white border border-gray-200">
                      <span className="text-[10px] font-bold uppercase text-gray-400 block mb-1">
                        {sourceTitle} (Sentence #{activePair.source_index + 1})
                      </span>
                      <p className="text-ink leading-relaxed">{activePair.source_sentence}</p>
                    </div>
                    <div className="p-2.5 rounded-xl bg-white border border-gray-200">
                      <span className="text-[10px] font-bold uppercase text-gray-400 block mb-1">
                        {targetTitle} (Sentence #{activePair.target_index + 1})
                      </span>
                      <p className="text-ink leading-relaxed">{activePair.target_sentence}</p>
                    </div>
                  </div>
                </div>
              )}

              {/* Side-by-side Document Highlights */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-2">
                <div className="p-5 rounded-2xl bg-gray-50/70 border border-gray-200/80">
                  <h4 className="font-bold text-xs uppercase tracking-wider text-ink-muted mb-3 flex items-center justify-between">
                    <span>{sourceTitle} (Source)</span>
                    <span>{result.source_word_count} words</span>
                  </h4>
                  {renderInteractiveSegments(result.segments_source)}
                </div>

                <div className="p-5 rounded-2xl bg-gray-50/70 border border-gray-200/80">
                  <h4 className="font-bold text-xs uppercase tracking-wider text-ink-muted mb-3 flex items-center justify-between">
                    <span>{targetTitle} (Compared)</span>
                    <span>{result.target_word_count} words</span>
                  </h4>
                  {renderInteractiveSegments(result.segments_target)}
                </div>
              </div>
            </div>

            {/* Metric Breakdown Chart & Algorithms Used */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <h3 className="font-bold text-sm text-ink mb-4">
                  Multi-Algorithm Contribution Breakdown (No Double Counting)
                </h3>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={result.metric_contributions || []}
                      layout="vertical"
                      margin={{ top: 5, right: 20, left: 40, bottom: 5 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
                      <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <YAxis dataKey="name" type="category" width={155} tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(val) => [`${val}%`, 'Score']} />
                      <Bar dataKey="score" radius={[0, 6, 6, 0]}>
                        {(result.metric_contributions || []).map((_, i) => (
                          <Cell
                            key={i}
                            fill={i === 0 ? '#027E6F' : i === 2 ? '#6366F1' : '#10B981'}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm space-y-4">
                <h3 className="font-bold text-sm text-ink flex items-center gap-2">
                  <Cpu className="w-4 h-4 text-brand-700" />
                  <span>Algorithms Executed</span>
                </h3>
                <ul className="space-y-2 text-xs text-ink-muted">
                  {(result.algorithms_used || []).map((alg, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <CheckCircle2 className="w-3.5 h-3.5 text-brand-600 shrink-0 mt-0.5" />
                      <span>{alg}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Optional Public Sources */}
            {result.external_sources && result.external_sources.length > 0 && (
              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <h3 className="font-bold text-sm text-ink mb-3 flex items-center gap-2">
                  <Globe className="w-4 h-4 text-brand-700" />
                  <span>Matched Public Sources ({result.external_sources.length})</span>
                </h3>
                <div className="space-y-3">
                  {result.external_sources.map((src, idx) => (
                    <div key={idx} className="p-4 rounded-2xl border border-gray-100 bg-gray-50/60 space-y-1.5 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <a
                          href={src.url}
                          target="_blank"
                          rel="noreferrer"
                          className="font-bold text-brand-800 hover:underline flex items-center gap-1"
                        >
                          <span>{src.title}</span>
                          <ExternalLink className="w-3 h-3" />
                        </a>
                        <span className="px-2 py-0.5 rounded-full bg-brand-100 text-brand-800 font-bold">
                          {src.similarity_percentage}% overlap ({src.provider})
                        </span>
                      </div>
                      <p className="text-ink-muted">{src.matched_passage}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Verbatim & Common Expression Phrases */}
            {result.matching_segments && result.matching_segments.length > 0 && (
              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <h3 className="font-bold text-sm text-ink mb-3 flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-brand-700" />
                  <span>Extracted Matching Phrases ({result.matching_segments.length})</span>
                </h3>
                <div className="space-y-2">
                  {result.matching_segments.map((seg, idx) => (
                    <div
                      key={idx}
                      className={`p-3 rounded-xl border text-xs flex items-center justify-between gap-4 ${
                        seg.match_type === 'common_expression'
                          ? 'bg-slate-50 border-slate-200 text-slate-700'
                          : 'bg-emerald-50/60 border-emerald-100 text-emerald-950'
                      }`}
                    >
                      <span className="font-medium font-sans">"{seg.phrase}"</span>
                      <div className="flex items-center gap-2 shrink-0">
                        {seg.match_type === 'common_expression' && (
                          <span className="px-2 py-0.5 rounded-full bg-slate-200 text-slate-700 text-[10px] font-bold">
                            Common Expression
                          </span>
                        )}
                        <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[11px] font-bold">
                          {seg.word_count} words
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      <FileUploadModal
        isOpen={!!uploadTarget}
        title={uploadTarget === 'source' ? `Upload ${sourceTitle}` : `Upload ${targetTitle}`}
        onClose={() => setUploadTarget(null)}
        onTextExtracted={(text, filename) => {
          if (uploadTarget === 'source') {
            setSourceDoc(text);
            setSourceTitle(filename);
          } else {
            setTargetDoc(text);
            setTargetTitle(filename);
          }
          setResult(null);
          setActivePairId(null);
        }}
      />
    </div>
  );
}
