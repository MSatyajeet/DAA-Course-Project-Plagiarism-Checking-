import React, { useState } from 'react';
import ToolSubnav from '../components/ToolSubnav';
import WordCounter, { countWords } from '../components/WordCounter';
import FileUploadModal from '../components/FileUploadModal';
import { useToast } from '../context/ToastContext';
import { api } from '../services/api';
import {
  ScanEye,
  Sparkles,
  Copy,
  Download,
  RotateCcw,
  Upload,
  AlertTriangle,
  Info,
  CheckCircle2,
  Activity,
  Layers,
  BarChart3,
  FileText,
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

export default function AIDetector() {
  const { addToast } = useToast();

  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [uploadOpen, setUploadOpen] = useState(false);

  const sampleAIText =
    `Furthermore, artificial intelligence algorithms exhibit high structural consistency in modern academic prose. ` +
    `In addition, machine learning models produce predictable syntactic sequences. ` +
    `Consequently, automated generation maintains uniform sentence length and low burstiness distributions across large document corpora.`;

  const sampleHumanText =
    `I started tinkering with the algorithm last Tuesday night. To be honest, nothing worked at first! ` +
    `But after rewriting the recurrence relation three times, the DP table finally showed the exact matching subsequence. What a relief.`;

  const sampleAcademicHumanText =
    `Although dynamic programming solves longest common subsequence problems in O(mn) time, memory pressure rises sharply for long DNA sequences. ` +
    `Hirschberg's 1975 divide-and-conquer refinement lowers auxiliary space to O(min(m, n)) without sacrificing exact optimality. ` +
    `When we benchmarked both variants on 4,000-token essays, cache locality mattered far more than raw instruction counts!`;

  const handleClear = () => {
    setText('');
    setResult(null);
  };

  const handleAnalyze = async () => {
    if (!text.trim()) {
      addToast('Please enter text to analyze.', 'error');
      return;
    }

    if (countWords(text) > 1000) {
      addToast('Word limit exceeded. Maximum 1,000 words allowed.', 'error');
      return;
    }

    setLoading(true);
    try {
      const data = await api.tools.detectAI(text);
      setResult(data);
      addToast('Multi-feature linguistic analysis complete', 'success');
    } catch (err) {
      addToast(err.message || 'Detection analysis failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (!result) return;
    const report = `TEXTWISE AI WRITING DETECTOR REPORT
====================================
Estimated AI-Pattern Likelihood: ${result.overall_ai_probability}% (±${result.uncertainty_margin}%)
Human-Like Likelihood: ${result.human_likelihood}%
Classification: ${result.classification}
Confidence: ${result.confidence_level}
Perplexity Score: ${result.perplexity_score}
Burstiness: ${result.burstiness_score}
Lexical Diversity: ${result.lexical_diversity_score}/100
Repetition Score: ${result.repetition_score}%
Transition Density: ${result.transition_density}/100w

Summary: ${result.analysis_summary}

${result.disclaimer}
`;
    navigator.clipboard.writeText(report);
    addToast('Detection report copied to clipboard', 'success');
  };

  const handleDownload = () => {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `TextWise-AI-Detection-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
    addToast('Detection JSON report downloaded', 'success');
  };

  const featureChartData = result
    ? [
        { name: 'Perplexity', score: Math.min(100, result.perplexity_score || 0), fill: '#027E6F' },
        { name: 'Lexical Diversity', score: result.lexical_diversity_score || 0, fill: '#10B981' },
        { name: 'Structure Var.', score: result.structure_variation_score || 0, fill: '#059669' },
        { name: 'Burstiness (×100)', score: Math.min(100, Math.round((result.burstiness_score || 0) * 100)), fill: '#34D399' },
        { name: 'Repetition', score: result.repetition_score || 0, fill: '#F59E0B' },
        { name: 'Complexity', score: result.complexity_score || 0, fill: '#6366F1' },
      ]
    : [];

  return (
    <div className="min-h-screen bg-[#F8FAF9]">
      <ToolSubnav />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center max-w-3xl mx-auto mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-brand-700 text-xs font-semibold mb-3">
            <ScanEye className="w-3.5 h-3.5" />
            <span>Multi-Feature Linguistic & Statistical Analyzer</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-ink tracking-tight">
            AI Writing Detector
          </h1>
          <p className="text-sm sm:text-base text-ink-muted mt-2">
            Evaluate burstiness, lexical diversity, n-gram repetition, syntactic opener variation, and transition density with sentence-level explanations and honest uncertainty bounds.
          </p>
        </div>

        {/* Text Input Container */}
        <div className="bg-white rounded-3xl border border-gray-200/90 shadow-editor overflow-hidden">
          <div className="px-6 py-3.5 bg-gray-50/80 border-b border-gray-100 flex flex-wrap items-center justify-between gap-4 text-xs">
            <div className="flex flex-wrap items-center gap-2">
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
                onClick={() => { setText(sampleAIText); setResult(null); }}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-amber-800 hover:bg-amber-50 font-medium transition"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>Synthetic Sample</span>
              </button>
              <button
                type="button"
                onClick={() => { setText(sampleHumanText); setResult(null); }}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-emerald-800 hover:bg-emerald-50 font-medium transition"
              >
                <span>Human Casual Sample</span>
              </button>
              <button
                type="button"
                onClick={() => { setText(sampleAcademicHumanText); setResult(null); }}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-brand-700 hover:bg-brand-50 font-medium transition"
              >
                <span>Human Academic Sample</span>
              </button>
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

          <div className="p-6">
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste or type text to inspect for AI writing patterns (recommend >= 40 words for meaningful statistical diagnostics, max 1,000 words)..."
              rows={9}
              className="w-full resize-none border-none focus:ring-0 p-0 text-sm sm:text-base text-ink placeholder:text-gray-400 leading-relaxed font-sans focus:outline-none"
            />
          </div>

          <div className="px-6 py-4 bg-gray-50/90 border-t border-gray-100 flex flex-col sm:flex-row items-center justify-between gap-4">
            <WordCounter text={text} maxWords={1000} />

            <button
              onClick={handleAnalyze}
              disabled={loading || !text.trim() || countWords(text) > 1000}
              className="w-full sm:w-auto px-8 py-3 rounded-2xl bg-brand-700 hover:bg-brand-800 text-white font-semibold text-sm shadow-md shadow-brand-700/20 disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Analyzing 14 Linguistic Features...</span>
                </>
              ) : (
                <>
                  <ScanEye className="w-4 h-4" />
                  <span>Analyze Text</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* RESULTS */}
        {result && (
          <div className="mt-10 space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-300">
            {/* Insufficient Data Banner */}
            {result.insufficient_data && result.insufficient_data_warning && (
              <div className="p-4 rounded-2xl bg-sky-50 border border-sky-200 text-sky-900 text-xs flex items-start gap-3">
                <Info className="w-4 h-4 text-sky-700 shrink-0 mt-0.5" />
                <div>
                  <strong>Insufficient Data Warning:</strong>
                  <p className="mt-0.5">{result.insufficient_data_warning}</p>
                </div>
              </div>
            )}

            {/* Top Score Banner */}
            <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-card">
              <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
                <div>
                  <span className="text-xs font-bold uppercase tracking-wider text-gray-400">
                    Probabilistic Pattern Estimate
                  </span>
                  <div className="flex flex-wrap items-baseline gap-3 mt-1">
                    <span className="text-4xl font-extrabold text-brand-800">
                      {result.overall_ai_probability}% AI-like
                    </span>
                    <span className="text-sm font-semibold text-emerald-700">
                      ({result.human_likelihood}% Human-like • ±{result.uncertainty_margin}% uncertainty)
                    </span>
                  </div>
                  <p className="text-xs text-ink font-semibold mt-1">
                    {result.classification} <span className="font-normal text-ink-muted">• Confidence: {result.confidence_level}</span>
                  </p>
                  <p className="text-xs text-ink-muted mt-2 leading-relaxed max-w-3xl">
                    {result.analysis_summary}
                  </p>
                </div>

                <div className="flex items-center gap-3 shrink-0">
                  <button
                    onClick={handleCopy}
                    className="px-4 py-2 rounded-xl border border-gray-200 hover:bg-gray-50 text-ink text-xs font-semibold transition flex items-center gap-1.5"
                  >
                    <Copy className="w-3.5 h-3.5" />
                    <span>Copy Summary</span>
                  </button>
                  <button
                    onClick={handleDownload}
                    className="px-4 py-2 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-semibold transition flex items-center gap-1.5 shadow-sm"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>Download JSON</span>
                  </button>
                </div>
              </div>

              {/* Statistical Metrics Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mt-6 pt-6 border-t border-gray-100">
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200/80">
                  <span className="text-[11px] font-semibold text-ink-muted block">Perplexity Index</span>
                  <span className="font-mono text-lg font-bold text-ink">{result.perplexity_score}</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200/80">
                  <span className="text-[11px] font-semibold text-ink-muted block">Burstiness (σ/μ)</span>
                  <span className="font-mono text-lg font-bold text-ink">{result.burstiness_score}</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200/80">
                  <span className="text-[11px] font-semibold text-ink-muted block">Lexical Diversity</span>
                  <span className="font-mono text-lg font-bold text-ink">{result.lexical_diversity_score}/100</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200/80">
                  <span className="text-[11px] font-semibold text-ink-muted block">Repetition Score</span>
                  <span className="font-mono text-lg font-bold text-ink">{result.repetition_score}%</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200/80">
                  <span className="text-[11px] font-semibold text-ink-muted block">Transition Density</span>
                  <span className="font-mono text-lg font-bold text-ink">{result.transition_density}/100w</span>
                </div>
                <div className="p-3.5 rounded-2xl bg-gray-50 border border-gray-200/80">
                  <span className="text-[11px] font-semibold text-ink-muted block">Structure Variation</span>
                  <span className="font-mono text-lg font-bold text-ink">{result.structure_variation_score}/100</span>
                </div>
              </div>

              {/* Disclaimer */}
              <div className="mt-5 p-4 rounded-2xl bg-amber-50/80 border border-amber-200/80 text-amber-900 text-xs flex items-start gap-3">
                <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
                <p className="leading-relaxed">{result.disclaimer}</p>
              </div>
            </div>

            {/* Chart + Predictability vs Human Indicators */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <h3 className="font-bold text-sm text-ink mb-4 flex items-center gap-2">
                  <BarChart3 className="w-4 h-4 text-brand-700" />
                  <span>Quantitative Linguistic Feature Profile</span>
                </h3>
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={featureChartData} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
                      <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="score" radius={[6, 6, 0, 0]}>
                        {featureChartData.map((entry, idx) => (
                          <Cell key={idx} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm space-y-5">
                <div>
                  <h4 className="font-bold text-sm text-ink mb-2.5 flex items-center gap-1.5">
                    <Activity className="w-4 h-4 text-brand-700" />
                    <span>Predictability Indicators</span>
                  </h4>
                  <div className="space-y-2 text-xs">
                    {(result.predictability_indicators || []).map((ind, idx) => (
                      <div key={idx} className="p-2.5 rounded-xl bg-gray-50 border border-gray-100">
                        <div className="flex items-center justify-between font-semibold text-ink">
                          <span>{ind.name}</span>
                          <span className="font-mono text-brand-800">{ind.value}</span>
                        </div>
                        <span className="text-[11px] text-ink-muted">{ind.signal}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="font-bold text-sm text-ink mb-2 flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4 text-emerald-700" />
                    <span>Human-Like Writing Cues</span>
                  </h4>
                  <ul className="space-y-1.5 text-xs text-ink-muted">
                    {(result.human_indicators || []).map((h, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 mt-1.5 shrink-0" />
                        <span>{h}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>

            {/* Paragraph-Level Analysis */}
            {result.paragraph_analyses && result.paragraph_analyses.length > 0 && (
              <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
                <h3 className="font-bold text-sm text-ink mb-4 flex items-center gap-2">
                  <FileText className="w-4 h-4 text-brand-700" />
                  <span>Paragraph-Level Analysis ({result.paragraph_analyses.length} paragraph(s))</span>
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {result.paragraph_analyses.map((p) => (
                    <div key={p.paragraph_index} className="p-4 rounded-2xl border border-gray-100 bg-gray-50/70 text-xs space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-ink">Paragraph #{p.paragraph_index}</span>
                        <span className="px-2 py-0.5 rounded-full bg-white border border-gray-200 font-semibold text-brand-800">
                          {p.pattern}
                        </span>
                      </div>
                      <p className="text-ink-muted italic">"{p.excerpt}"</p>
                      <div className="flex flex-wrap gap-3 pt-1 text-[11px] text-gray-500 font-mono">
                        <span>{p.word_count} words</span>
                        <span>{p.sentence_count} sentences</span>
                        <span>burstiness: {p.burstiness}</span>
                        <span>markers: {p.transition_marker_count}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Sentence-Level Highlighting with Specific Reasons */}
            <div className="bg-white rounded-3xl border border-gray-200 p-6 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4 pb-3 border-b border-gray-100">
                <h3 className="font-bold text-sm text-ink flex items-center gap-2">
                  <Layers className="w-4 h-4 text-brand-700" />
                  <span>Sentence-Level Breakdown ({result.sentences.length} sentences)</span>
                </h3>

                <div className="flex items-center gap-4 text-xs">
                  <span className="flex items-center gap-1.5">
                    <span className="w-3 h-3 rounded bg-amber-100 border border-amber-300" />
                    <span>Synthetic Pattern</span>
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="w-3 h-3 rounded bg-emerald-100 border border-emerald-300" />
                    <span>Human Flow</span>
                  </span>
                </div>
              </div>

              <div className="space-y-3">
                {result.sentences.map((sent, idx) => {
                  let badgeBg = 'bg-emerald-50 text-emerald-800 border-emerald-200';
                  let sentBg = 'bg-gray-50/50 border border-gray-100';
                  if (sent.label === 'AI-like') {
                    badgeBg = 'bg-amber-50 text-amber-900 border-amber-300';
                    sentBg = 'bg-amber-50/40 border border-amber-200/70';
                  } else if (sent.label === 'Mixed') {
                    badgeBg = 'bg-slate-100 text-slate-800 border-slate-200';
                    sentBg = 'bg-slate-50/60 border border-slate-200/70';
                  }

                  return (
                    <div key={idx} className={`p-4 rounded-2xl transition-colors space-y-2 ${sentBg}`}>
                      <div className="flex items-start justify-between gap-4">
                        <p className="text-sm text-ink leading-relaxed">{sent.sentence}</p>
                        <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full border shrink-0 ${badgeBg}`}>
                          {sent.label} ({sent.ai_probability}%)
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-ink-muted">
                        <div className="flex flex-wrap gap-1.5">
                          {(sent.reasons || []).map((reason, rIdx) => (
                            <span key={rIdx} className="px-2 py-0.5 rounded bg-white border border-gray-200/80">
                              {reason}
                            </span>
                          ))}
                        </div>
                        <span className="font-mono text-gray-400">
                          {sent.word_count || 0} words • entropy {sent.perplexity}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </main>

      <FileUploadModal
        isOpen={uploadOpen}
        title="Upload Document for AI Detection"
        onClose={() => setUploadOpen(false)}
        onTextExtracted={(extractedText) => {
          setText(extractedText);
          setResult(null);
        }}
      />
    </div>
  );
}
