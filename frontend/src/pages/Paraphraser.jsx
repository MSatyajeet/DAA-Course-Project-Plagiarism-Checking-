import React, { useState } from 'react';
import ToolSubnav from '../components/ToolSubnav';
import WordCounter, { countWords } from '../components/WordCounter';
import FileUploadModal from '../components/FileUploadModal';
import DiffViewer from '../components/DiffViewer';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import {
  RefreshCw,
  Sparkles,
  Copy,
  Download,
  RotateCcw,
  Upload,
  Info,
  CheckCircle2,
  AlertTriangle,
  ShieldCheck,
} from 'lucide-react';

const MODES = [
  { id: 'Standard', label: 'Standard', desc: 'Balanced rephrasing with restructured clauses' },
  { id: 'Fluency', label: 'Fluency', desc: 'Smooth transitions and natural reading flow' },
  { id: 'Formal', label: 'Formal', desc: 'Academic and professional register' },
  { id: 'Simple', label: 'Simple', desc: 'Clear, accessible everyday language' },
  { id: 'Creative', label: 'Creative', desc: 'Expressive sentence construction preserving facts' },
];

export default function Paraphraser() {
  const { addToast } = useToast();
  const { isAuthenticated } = useAuth();

  const [text, setText] = useState('');
  const [selectedMode, setSelectedMode] = useState('Standard');
  const [saveToHistory, setSaveToHistory] = useState(true);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [failureBanner, setFailureBanner] = useState(null);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [variationSeed, setVariationSeed] = useState(0);

  const sampleText =
    `Technology has significantly transformed the modern education system. ` +
    `Students can now access learning materials from anywhere.`;

  const handleLoadSample = () => {
    setText(sampleText);
    setResult(null);
    setFailureBanner(null);
    setVariationSeed(0);
    addToast('Sample text loaded', 'info');
  };

  const handleClear = () => {
    setText('');
    setResult(null);
    setFailureBanner(null);
    setVariationSeed(0);
  };

  const runParaphrase = async (isRegenerate = false, targetMode = selectedMode) => {
    if (!text.trim()) {
      addToast('Please enter text to paraphrase.', 'error');
      return;
    }

    if (countWords(text) > 1000) {
      addToast('Word limit exceeded. Maximum 1,000 words allowed.', 'error');
      return;
    }

    const nextSeed = isRegenerate ? variationSeed + 1 : 0;
    setLoading(true);
    setFailureBanner(null);
    try {
      const data = await api.tools.paraphrase(text, targetMode, {
        regenerate: isRegenerate,
        variation_seed: nextSeed,
        save_to_history: isAuthenticated && saveToHistory,
      });

      if (data.status === 'failed' || !data.validation_passed || !data.paraphrased_text) {
        // Retain previous successful output if regeneration failed
        setFailureBanner({
          message: data.status_note || 'A satisfactory rewrite could not be validated.',
          warnings: data.warnings || [],
          provider: data.provider_used,
        });
        addToast('Rewrite did not pass quality validation. You can retry.', 'error');
      } else {
        setVariationSeed(nextSeed);
        setResult(data);
        addToast(
          isRegenerate
            ? `Generated fresh ${targetMode} variation (#${nextSeed + 1})!`
            : `Text paraphrased in ${targetMode} mode!`,
          'success'
        );
      }
    } catch (err) {
      setFailureBanner({
        message: err.message || 'Paraphrasing request failed.',
        warnings: [],
      });
      addToast(err.message || 'Paraphrasing failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (!result?.paraphrased_text) return;
    navigator.clipboard.writeText(result.paraphrased_text);
    addToast('Paraphrased text copied to clipboard', 'success');
  };

  const handleDownload = () => {
    if (!result?.paraphrased_text) return;
    const content = `TEXTWISE PARAPHRASING REPORT (${result.mode} Mode)
=====================================
Provider: ${result.provider_used}
Validation Passed: ${result.validation_passed ? 'Yes' : 'No'}
Meaning Preserved: ${result.meaning_preserved ? 'Yes' : 'No'}

ORIGINAL TEXT:
${result.original_text}

PARAPHRASED VERSION:
${result.paraphrased_text}
`;
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `TextWise-Paraphrase-${result.mode}-${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
    addToast('Paraphrased report downloaded', 'success');
  };

  return (
    <div className="min-h-screen bg-[#F8FAF9]">
      <ToolSubnav />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center max-w-3xl mx-auto mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-brand-700 text-xs font-semibold mb-3">
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Context-Aware Restructuring & Tone Rewriter</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-ink tracking-tight">
            Paraphrasing Tool
          </h1>
          <p className="text-sm sm:text-base text-ink-muted mt-2">
            Restructure sentences and refine tone across Standard, Fluency, Formal, Simple, and Creative modes with automated output validation and meaning preservation checks.
          </p>
        </div>

        {/* Mode Selector Bar */}
        <div className="flex items-center justify-center mb-6">
          <div className="bg-white p-1.5 rounded-2xl border border-gray-200 shadow-sm flex items-center gap-1 overflow-x-auto no-scrollbar max-w-full">
            {MODES.map((mode) => (
              <button
                key={mode.id}
                onClick={() => {
                  setSelectedMode(mode.id);
                  if (text.trim() && result) {
                    runParaphrase(false, mode.id);
                  }
                }}
                className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold transition-all whitespace-nowrap ${
                  selectedMode === mode.id
                    ? 'bg-brand-700 text-white shadow-sm'
                    : 'text-ink-muted hover:text-ink hover:bg-gray-100'
                }`}
              >
                {mode.label}
              </button>
            ))}
          </div>
        </div>

        {/* Failure / Validation Warning Banner */}
        {failureBanner && (
          <div className="mb-6 p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-900 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="w-4 h-4 text-rose-700 shrink-0 mt-0.5" />
              <div className="space-y-1">
                <strong>Rewrite Validation Notice:</strong>
                <p>{failureBanner.message}</p>
                {failureBanner.warnings?.length > 0 && (
                  <ul className="list-disc pl-4 text-rose-800">
                    {failureBanner.warnings.map((w, idx) => (
                      <li key={idx}>{w}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
            <button
              type="button"
              onClick={() => runParaphrase(true)}
              disabled={loading}
              className="px-4 py-2 rounded-xl bg-rose-700 hover:bg-rose-800 text-white font-semibold shrink-0 transition"
            >
              Retry Rewrite
            </button>
          </div>
        )}

        {/* Side-by-side Editor Container */}
        <div className="bg-white rounded-3xl border border-gray-200/90 shadow-editor overflow-hidden">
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
              {isAuthenticated && (
                <label className="flex items-center gap-1.5 cursor-pointer text-ink-muted hover:text-ink pl-2 border-l border-gray-200">
                  <input
                    type="checkbox"
                    checked={saveToHistory}
                    onChange={(e) => setSaveToHistory(e.target.checked)}
                    className="rounded text-brand-700 focus:ring-brand-500"
                  />
                  <span>Save to History</span>
                </label>
              )}
            </div>

            <button
              type="button"
              onClick={handleClear}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-gray-500 hover:text-rose-600 hover:bg-rose-50 font-medium transition"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Clear</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-gray-100">
            {/* Input Left */}
            <div className="p-6 flex flex-col h-[380px]">
              <span className="text-xs font-bold uppercase tracking-wider text-gray-400 mb-2">
                Original Text
              </span>
              <textarea
                value={text}
                onChange={(e) => {
                  setText(e.target.value);
                  setVariationSeed(0);
                }}
                placeholder="Enter or paste text to paraphrase (max 1,000 words)..."
                className="w-full flex-1 resize-none border-none focus:ring-0 p-0 text-sm text-ink placeholder:text-gray-400 leading-relaxed font-sans focus:outline-none"
              />
              <div className="pt-3 border-t border-gray-100">
                <WordCounter text={text} maxWords={1000} />
              </div>
            </div>

            {/* Output Right */}
            <div className="p-6 flex flex-col h-[380px] bg-gray-50/40">
              <div className="flex items-center justify-between mb-2 gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-brand-800">
                  Paraphrased ({result?.mode || selectedMode})
                  {result && (
                    <span className="ml-2 text-[10px] font-semibold text-gray-400">
                      Var #{(result.variation_seed || 0) + 1}
                    </span>
                  )}
                </span>
                {result?.paraphrased_text && (
                  <div className="flex items-center gap-2.5">
                    <button
                      type="button"
                      onClick={() => runParaphrase(true)}
                      disabled={loading}
                      className="text-xs text-brand-700 hover:text-brand-900 font-semibold flex items-center gap-1 disabled:opacity-50"
                      title="Generate a fresh variation"
                    >
                      <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
                      <span>Regenerate</span>
                    </button>
                    <button
                      type="button"
                      onClick={handleCopy}
                      className="text-xs text-ink-muted hover:text-brand-700 flex items-center gap-1"
                    >
                      <Copy className="w-3 h-3" />
                      <span>Copy</span>
                    </button>
                    <button
                      type="button"
                      onClick={handleDownload}
                      className="text-xs text-ink-muted hover:text-brand-700 flex items-center gap-1"
                    >
                      <Download className="w-3 h-3" />
                      <span>Download</span>
                    </button>
                  </div>
                )}
              </div>

              <div className="flex-1 overflow-y-auto text-sm text-ink leading-relaxed">
                {result?.paraphrased_text ? (
                  <DiffViewer segments={result.diff_segments} emptyMessage={result.paraphrased_text} />
                ) : (
                  <span className="text-gray-400 italic text-xs">
                    Restructured and rephrased text with highlighted changes will appear here after clicking Paraphrase Text.
                  </span>
                )}
              </div>

              <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
                <WordCounter text={result?.paraphrased_text || ''} maxWords={1000} />
              </div>
            </div>
          </div>

          <div className="px-6 py-4 bg-gray-50/90 border-t border-gray-100 flex flex-col sm:flex-row items-center justify-between gap-4">
            <span className="text-xs text-ink-muted">
              Mode: <strong>{selectedMode}</strong> • {MODES.find((m) => m.id === selectedMode)?.desc}
            </span>

            <div className="flex flex-wrap items-center gap-3 w-full sm:w-auto">
              {result?.paraphrased_text && (
                <button
                  type="button"
                  onClick={() => runParaphrase(true)}
                  disabled={loading || !text.trim() || countWords(text) > 1000}
                  className="flex-1 sm:flex-initial px-5 py-3 rounded-2xl border border-brand-200 bg-white hover:bg-brand-50 text-brand-800 font-semibold text-sm disabled:opacity-50 transition-all flex items-center justify-center gap-2"
                >
                  <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                  <span>Regenerate</span>
                </button>
              )}

              <button
                onClick={() => runParaphrase(false)}
                disabled={loading || !text.trim() || countWords(text) > 1000}
                className="flex-1 sm:flex-initial px-8 py-3 rounded-2xl bg-brand-700 hover:bg-brand-800 text-white font-semibold text-sm shadow-md shadow-brand-700/20 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
              >
                {loading ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    <span>Rewriting ({selectedMode})...</span>
                  </>
                ) : (
                  <>
                    <RefreshCw className="w-4 h-4" />
                    <span>Paraphrase Text</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Quality & Validation Panel */}
        {result && (
          <div className="mt-8 grid grid-cols-1 lg:grid-cols-3 gap-6 animate-in fade-in slide-in-from-bottom-4 duration-300">
            <div className="lg:col-span-2 bg-white rounded-3xl border border-gray-200 p-6 shadow-sm space-y-4">
              <h3 className="font-bold text-sm text-ink flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-brand-700" />
                <span>Restructuring & Changes Summary</span>
              </h3>
              <ul className="space-y-2 text-xs text-ink-muted">
                {(result.changes_made || []).map((c, idx) => (
                  <li key={idx} className="p-2.5 rounded-xl bg-gray-50 border border-gray-100 flex items-center gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-brand-600 shrink-0" />
                    <span>{c}</span>
                  </li>
                ))}
              </ul>
              {result.status_note && (
                <div className="p-3 rounded-xl bg-brand-50/50 border border-brand-100 text-[11px] text-ink-muted flex items-start gap-2">
                  <Info className="w-4 h-4 text-brand-700 shrink-0 mt-0.5" />
                  <span>{result.status_note}</span>
                </div>
              )}
            </div>

            <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm space-y-3 text-xs">
              <h3 className="font-bold text-sm text-ink flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-brand-700" />
                <span>Quality & Validation Checks</span>
              </h3>
              <div className="p-3 rounded-xl bg-gray-50 border border-gray-100 flex items-center justify-between">
                <span className="text-ink-muted">Provider</span>
                <strong className="text-ink">{result.provider_used}</strong>
              </div>
              <div className="p-3 rounded-xl bg-gray-50 border border-gray-100 flex items-center justify-between">
                <span className="text-ink-muted">External AI</span>
                <strong className={result.engine_configured ? 'text-emerald-700' : 'text-amber-700'}>
                  {result.engine_configured ? 'Active' : 'Local NLP Mode'}
                </strong>
              </div>
              <div className="p-3 rounded-xl bg-gray-50 border border-gray-100 flex items-center justify-between">
                <span className="text-ink-muted">Output Validation</span>
                <strong className={result.validation_passed ? 'text-emerald-700' : 'text-rose-700'}>
                  {result.validation_passed ? 'Passed' : 'Failed'}
                </strong>
              </div>
              <div className="p-3 rounded-xl bg-gray-50 border border-gray-100 flex items-center justify-between">
                <span className="text-ink-muted">Meaning Preservation</span>
                <strong className={result.meaning_preserved ? 'text-emerald-700' : 'text-rose-700'}>
                  {result.meaning_preserved ? 'Verified' : 'Warning'}
                </strong>
              </div>
              <div className="p-3 rounded-xl bg-gray-50 border border-gray-100 flex items-center justify-between">
                <span className="text-ink-muted">Words (Before → After)</span>
                <strong className="font-mono text-ink">
                  {result.original_word_count} → {result.paraphrased_word_count}
                </strong>
              </div>
            </div>
          </div>
        )}
      </main>

      <FileUploadModal
        isOpen={uploadOpen}
        title="Upload Document to Paraphrase"
        onClose={() => setUploadOpen(false)}
        onTextExtracted={(extractedText) => {
          setText(extractedText);
          setResult(null);
          setFailureBanner(null);
          setVariationSeed(0);
        }}
      />
    </div>
  );
}
