import React, { useState } from 'react';
import ToolSubnav from '../components/ToolSubnav';
import WordCounter, { countWords } from '../components/WordCounter';
import FileUploadModal from '../components/FileUploadModal';
import DiffViewer from '../components/DiffViewer';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import {
  Wand2,
  Sparkles,
  Copy,
  Download,
  RotateCcw,
  Upload,
  ShieldAlert,
  RefreshCw,
  CheckCircle2,
  Info,
  AlertTriangle,
  ShieldCheck,
} from 'lucide-react';

const STYLES = [
  { id: 'Natural', label: 'Natural Flow', desc: 'Rhythmic human cadence and smooth transitions' },
  { id: 'Conversational', label: 'Conversational', desc: 'Warm, approachable everyday voice & contractions' },
  { id: 'Clear', label: 'Crystal Clear', desc: 'Crisp, direct prose free of jargon and filler' },
  { id: 'Professional', label: 'Professional', desc: 'Polished executive & academic clarity' },
];

const INTENSITIES = [
  { id: 'Light', label: 'Light', desc: 'Gentle flow polish (~15% rewrite)' },
  { id: 'Balanced', label: 'Balanced', desc: 'Natural cadence & vocabulary rewrite' },
  { id: 'Deep', label: 'Deep', desc: 'Thorough sentence & structure transformation' },
];

function computeSimpleDiffSegments(origText, altText) {
  const origWords = new Set((origText || '').toLowerCase().match(/\b\w+(?:'\w+)?\b/g) || []);
  return (altText || '').split(/\s+/).filter(Boolean).map((w) => {
    const clean = w.toLowerCase().replace(/^[^\w]+|[^\w]+$/g, '');
    return {
      text: w,
      type: clean && origWords.has(clean) ? 'match' : 'inserted',
    };
  });
}

export default function AIHumanizer() {
  const { addToast } = useToast();
  const { isAuthenticated } = useAuth();

  const [text, setText] = useState('');
  const [selectedStyle, setSelectedStyle] = useState('Natural');
  const [selectedIntensity, setSelectedIntensity] = useState('Balanced');
  const [saveToHistory, setSaveToHistory] = useState(true);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [activeAltIdx, setActiveAltIdx] = useState(0);
  const [failureBanner, setFailureBanner] = useState(null);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [variationSeed, setVariationSeed] = useState(0);

  const sampleText =
    `Furthermore, it is important to note that the computational framework facilitates superior results. ` +
    `In conclusion, algorithmic complexity demonstrates optimal efficiency under typical processing constraints.`;

  const handleLoadSample = () => {
    setText(sampleText);
    setResult(null);
    setFailureBanner(null);
    setVariationSeed(0);
    addToast('Sample robotic prose loaded', 'info');
  };

  const handleClear = () => {
    setText('');
    setResult(null);
    setFailureBanner(null);
    setVariationSeed(0);
  };

  const runHumanize = async (isRegenerate = false, targetStyle = selectedStyle, targetIntensity = selectedIntensity) => {
    if (!text.trim()) {
      addToast('Please enter text to humanize.', 'error');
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
      const data = await api.tools.humanizeAI(text, targetStyle, {
        intensity: targetIntensity,
        regenerate: isRegenerate,
        variation_seed: nextSeed,
        save_to_history: isAuthenticated && saveToHistory,
      });

      if (data.status === 'failed' || !data.validation_passed || !data.humanized_text) {
        // Retain previous successful output if regeneration fails
        setFailureBanner({
          message: data.status_note || 'A satisfactory humanized rewrite could not be validated.',
          warnings: data.warnings || [],
          provider: data.provider_used,
        });
        addToast('Humanization did not pass quality validation. You can retry.', 'error');
      } else {
        setVariationSeed(nextSeed);
        setActiveAltIdx(0);
        setResult(data);
        addToast(
          isRegenerate
            ? `Generated fresh ${targetStyle} variation (#${nextSeed + 1})!`
            : `Text humanized in ${targetStyle} style (${targetIntensity})!`,
          'success'
        );
      }
    } catch (err) {
      setFailureBanner({
        message: err.message || 'Humanization request failed.',
        warnings: [],
      });
      addToast(err.message || 'Humanization failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const activeAlternatives = result?.alternatives?.length ? result.alternatives : (result?.humanized_text ? [result.humanized_text] : []);
  const activeOutputText = activeAlternatives[activeAltIdx] || result?.humanized_text || '';
  const activeSegments = activeAltIdx === 0 && result?.diff_segments?.length
    ? result.diff_segments
    : computeSimpleDiffSegments(result?.original_text, activeOutputText);

  const handleCopy = () => {
    if (!activeOutputText) return;
    navigator.clipboard.writeText(activeOutputText);
    addToast('Humanized text copied to clipboard', 'success');
  };

  const handleDownload = () => {
    if (!activeOutputText) return;
    const changesTxt = (result.changes_made || []).map((c) => `- ${c}`).join('\n');
    const content = `TEXTWISE AI HUMANIZER REPORT (${result.style} Style • ${result.intensity || selectedIntensity} Intensity)
=====================================
Provider: ${result.provider_used}
Validation Passed: ${result.validation_passed ? 'Yes' : 'No'}
Meaning Preserved: ${result.meaning_preserved ? 'Yes' : 'No'}
Variation: #${(result.variation_seed || 0) + 1} (Draft ${activeAltIdx + 1})
Word Count: ${result.original_word_count} -> ${countWords(activeOutputText)}

ORIGINAL TEXT:
${result.original_text}

HUMANIZED OUTPUT:
${activeOutputText}

CHANGES APPLIED:
${changesTxt}

${result.disclaimer}
`;
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `TextWise-Humanized-${result.style}-${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
    addToast('Humanized document downloaded', 'success');
  };

  return (
    <div className="min-h-screen bg-[#F8FAF9]">
      <ToolSubnav />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center max-w-3xl mx-auto mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-brand-700 text-xs font-semibold mb-3">
            <Wand2 className="w-3.5 h-3.5" />
            <span>Context-Aware Cadence & Natural Voice Refiner</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-ink tracking-tight">
            AI Humanizer
          </h1>
          <p className="text-sm sm:text-base text-ink-muted mt-2">
            Transform stiff, repetitive, or formulaic prose into natural, readable writing across four distinct tones while preserving facts, figures, and technical terms.
          </p>
        </div>

        {/* Style & Intensity Selector Bar */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 mb-6">
          <div className="bg-white p-1.5 rounded-2xl border border-gray-200 shadow-sm flex items-center gap-1 overflow-x-auto no-scrollbar max-w-full">
            {STYLES.map((style) => (
              <button
                key={style.id}
                onClick={() => {
                  setSelectedStyle(style.id);
                  if (text.trim() && result) {
                    runHumanize(false, style.id, selectedIntensity);
                  }
                }}
                className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold transition-all whitespace-nowrap ${
                  selectedStyle === style.id
                    ? 'bg-brand-700 text-white shadow-sm'
                    : 'text-ink-muted hover:text-ink hover:bg-gray-100'
                }`}
              >
                {style.label}
              </button>
            ))}
          </div>

          <div className="bg-white p-1.5 rounded-2xl border border-gray-200 shadow-sm flex items-center gap-1" title="Rewrite Strength">
            <span className="text-[11px] font-bold uppercase tracking-wider text-gray-400 px-2">Level:</span>
            {INTENSITIES.map((lvl) => (
              <button
                key={lvl.id}
                type="button"
                onClick={() => {
                  setSelectedIntensity(lvl.id);
                  if (text.trim() && result) {
                    runHumanize(false, selectedStyle, lvl.id);
                  }
                }}
                title={lvl.desc}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-all whitespace-nowrap ${
                  selectedIntensity === lvl.id
                    ? 'bg-ink text-white shadow-sm'
                    : 'text-ink-muted hover:text-ink hover:bg-gray-100'
                }`}
              >
                {lvl.label}
              </button>
            ))}
          </div>
        </div>

        {/* Validation / Failure Notice */}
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
              onClick={() => runHumanize(true)}
              disabled={loading}
              className="px-4 py-2 rounded-xl bg-rose-700 hover:bg-rose-800 text-white font-semibold shrink-0 transition"
            >
              Retry Humanization
            </button>
          </div>
        )}

        {/* Editor Container */}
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
            {/* Input */}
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
                placeholder="Paste robotic, AI-generated, or formulaic text to humanize (max 1,000 words)..."
                className="w-full flex-1 resize-none border-none focus:ring-0 p-0 text-sm text-ink placeholder:text-gray-400 leading-relaxed font-sans focus:outline-none"
              />
              <div className="pt-3 border-t border-gray-100">
                <WordCounter text={text} maxWords={1000} />
              </div>
            </div>

            {/* Output */}
            <div className="p-6 flex flex-col h-[380px] bg-gray-50/40">
              <div className="flex flex-wrap items-center justify-between mb-2 gap-2">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-xs font-bold uppercase tracking-wider text-brand-800">
                    Humanized Output ({result?.style || selectedStyle} • {result?.intensity || selectedIntensity})
                  </span>
                  {activeAlternatives.length > 1 && (
                    <div className="flex items-center gap-1 bg-white border border-gray-200 rounded-lg p-0.5">
                      {activeAlternatives.map((_, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => setActiveAltIdx(idx)}
                          className={`px-2 py-0.5 rounded-md text-[11px] font-semibold transition ${
                            activeAltIdx === idx
                              ? 'bg-brand-700 text-white'
                              : 'text-ink-muted hover:bg-gray-100'
                          }`}
                        >
                          Draft {idx + 1}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
                {activeOutputText && (
                  <div className="flex items-center gap-2.5">
                    <button
                      type="button"
                      onClick={() => runHumanize(true)}
                      disabled={loading}
                      className="text-xs text-brand-700 hover:text-brand-900 font-semibold flex items-center gap-1 disabled:opacity-50"
                      title="Generate a fresh rewrite variation"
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
                {activeOutputText ? (
                  <DiffViewer segments={activeSegments} emptyMessage={activeOutputText} />
                ) : (
                  <span className="text-gray-400 italic text-xs">
                    Humanized prose with highlighted phrase improvements will appear here.
                  </span>
                )}
              </div>

              <div className="pt-3 border-t border-gray-100 flex items-center justify-between">
                <WordCounter text={activeOutputText} maxWords={1000} />
              </div>
            </div>
          </div>

          <div className="px-6 py-4 bg-gray-50/90 border-t border-gray-100 flex flex-col sm:flex-row items-center justify-between gap-4">
            <span className="text-xs text-ink-muted">
              Style: <strong>{selectedStyle}</strong> ({selectedIntensity}) • {STYLES.find((s) => s.id === selectedStyle)?.desc}
            </span>

            <div className="flex flex-wrap items-center gap-3 w-full sm:w-auto">
              {result?.humanized_text && (
                <button
                  type="button"
                  onClick={() => runHumanize(true)}
                  disabled={loading || !text.trim() || countWords(text) > 1000}
                  className="flex-1 sm:flex-initial px-5 py-3 rounded-2xl border border-brand-200 bg-white hover:bg-brand-50 text-brand-800 font-semibold text-sm disabled:opacity-50 transition-all flex items-center justify-center gap-2"
                >
                  <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                  <span>Regenerate</span>
                </button>
              )}

              <button
                onClick={() => runHumanize(false)}
                disabled={loading || !text.trim() || countWords(text) > 1000}
                className="flex-1 sm:flex-initial px-8 py-3 rounded-2xl bg-brand-700 hover:bg-brand-800 text-white font-semibold text-sm shadow-md shadow-brand-700/20 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
              >
                {loading ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    <span>Rewriting in {selectedStyle} Style...</span>
                  </>
                ) : (
                  <>
                    <Wand2 className="w-4 h-4" />
                    <span>Humanize Text</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Quality Evaluation & Validation Info */}
        {result && (
          <div className="mt-8 grid grid-cols-1 lg:grid-cols-3 gap-6 animate-in fade-in slide-in-from-bottom-4 duration-300">
            <div className="lg:col-span-2 bg-white rounded-3xl border border-gray-200 p-6 shadow-sm space-y-4">
              <h3 className="font-bold text-sm text-ink flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-brand-700" />
                <span>Structural & Stylistic Changes Applied</span>
              </h3>
              <ul className="space-y-2 text-xs text-ink-muted">
                {(result.changes_made || []).map((chg, idx) => (
                  <li key={idx} className="p-2.5 rounded-xl bg-gray-50 border border-gray-100 flex items-center gap-2">
                    <span className="w-1.5 h-1.5 rounded-full bg-brand-600 shrink-0" />
                    <span>{chg}</span>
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

            <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm space-y-2.5 text-xs">
              <h3 className="font-bold text-sm text-ink flex items-center gap-2 mb-1">
                <ShieldCheck className="w-4 h-4 text-brand-700" />
                <span>Quality & Validation Status</span>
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
                  {result.original_word_count} → {result.humanized_word_count}
                </strong>
              </div>
              <div className="p-3 rounded-xl bg-gray-50 border border-gray-100 flex items-center justify-between">
                <span className="text-ink-muted">Readability (Flesch)</span>
                <strong className="font-mono text-ink">
                  {result.quality_metrics?.readability_before ?? '-'} → {result.quality_metrics?.readability_after ?? '-'}
                </strong>
              </div>
            </div>
          </div>
        )}

        {/* Ethical Disclaimer */}
        {result?.disclaimer && (
          <div className="mt-6 p-4 rounded-2xl bg-white border border-gray-200 text-xs text-ink-muted flex items-start gap-3 shadow-sm">
            <ShieldAlert className="w-4 h-4 text-brand-700 shrink-0 mt-0.5" />
            <span className="leading-relaxed">{result.disclaimer}</span>
          </div>
        )}
      </main>

      <FileUploadModal
        isOpen={uploadOpen}
        title="Upload Document to Humanize"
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
