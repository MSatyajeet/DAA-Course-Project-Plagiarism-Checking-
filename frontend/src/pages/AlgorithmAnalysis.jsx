import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import DPTableVisualizer from '../components/DPTableVisualizer';
import {
  Binary,
  Cpu,
  Layers,
  LineChart as LineChartIcon,
  Play,
  RotateCcw,
  Sparkles,
  CheckCircle2,
  Table,
  Zap,
} from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts';

export default function AlgorithmAnalysis() {
  const { addToast } = useToast();

  const [benchmarkData, setBenchmarkData] = useState([]);
  const [benchmarking, setBenchmarking] = useState(false);

  // Live mini DP tester
  const [testStr1, setTestStr1] = useState('ALGORITHM');
  const [testStr2, setTestStr2] = useState('ALLIGATOR');
  const [testResult, setTestResult] = useState(null);
  const [testLoading, setTestLoading] = useState(false);

  const fetchBenchmarks = async () => {
    setBenchmarking(true);
    try {
      const data = await api.tools.getBenchmark('20,50,100,200,400');
      setBenchmarkData(data.benchmarks);
      addToast('Empirical runtime benchmarks updated', 'success');
    } catch (err) {
      addToast('Failed to load benchmarks', 'error');
    } finally {
      setBenchmarking(false);
    }
  };

  useEffect(() => {
    fetchBenchmarks();
    handleRunTest();
  }, []);

  const handleRunTest = async () => {
    if (!testStr1.trim() || !testStr2.trim()) return;
    setTestLoading(true);
    try {
      const data = await api.tools.checkSimilarity({
        doc1: testStr1,
        doc2: testStr2,
        include_dp_table: true,
        dp_table_limit: 15,
        save_to_history: false,
      });
      setTestResult(data);
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setTestLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAF9] py-10">
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
        
        {/* Page Header */}
        <div className="text-center max-w-3xl mx-auto">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-brand-700 text-xs font-semibold mb-3">
            <Binary className="w-3.5 h-3.5" />
            <span>Design and Analysis of Algorithms (DAA) Theoretical Study</span>
          </div>
          <h1 className="text-3xl sm:text-5xl font-extrabold text-ink tracking-tight">
            Algorithm Complexity & Analysis
          </h1>
          <p className="text-sm sm:text-base text-ink-muted mt-3">
            In-depth formal exploration of Dynamic Programming paradigms, recurrence relations, Big-O space-time complexity bounds, and empirical Python benchmarks.
          </p>
        </div>

        {/* Algorithm Formal Breakdown Cards */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          
          {/* LCS Card */}
          <div className="bg-white rounded-3xl p-7 border border-gray-200 shadow-sm space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <h2 className="text-lg font-bold text-ink flex items-center gap-2">
                <Cpu className="w-5 h-5 text-brand-700" />
                <span>Longest Common Subsequence (LCS)</span>
              </h2>
              <span className="font-mono text-xs px-2.5 py-1 rounded bg-brand-50 text-brand-800 font-bold">
                O(mn) Time & Space
              </span>
            </div>

            <p className="text-xs text-ink-muted leading-relaxed">
              LCS finds the longest sequence that appears in the same relative order in both strings, but not necessarily contiguously. It exhibits optimal substructure and overlapping subproblems, making it a canonical Dynamic Programming problem.
            </p>

            <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200 font-mono text-xs space-y-2">
              <p className="font-semibold text-brand-900">Recurrence Formulation:</p>
              <div className="p-2.5 rounded-lg bg-white border border-gray-200 leading-relaxed text-ink">
                dp[i][j] = 0 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; if i == 0 or j == 0<br />
                dp[i][j] = dp[i-1][j-1] + 1 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; if s1[i-1] == s2[j-1]<br />
                dp[i][j] = max(dp[i-1][j], dp[i][j-1]) &nbsp; otherwise
              </div>
            </div>

            <div className="text-xs space-y-2 text-ink-muted">
              <h3 className="font-semibold text-ink">Complexity Analysis:</h3>
              <ul className="list-disc pl-5 space-y-1">
                <li><strong>Time Complexity:</strong> O(m × n) where m = |s1| and n = |s2|. Every cell in the (m+1) × (n+1) matrix requires O(1) comparison and max computation.</li>
                <li><strong>Space Complexity:</strong> O(m × n) to store the full DP matrix enabling traceback to reconstruct the exact string sequence. (Can be reduced to O(min(m, n)) if only length is needed).</li>
              </ul>
            </div>
          </div>

          {/* Levenshtein Card */}
          <div className="bg-white rounded-3xl p-7 border border-gray-200 shadow-sm space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <h2 className="text-lg font-bold text-ink flex items-center gap-2">
                <Layers className="w-5 h-5 text-brand-700" />
                <span>Levenshtein Edit Distance</span>
              </h2>
              <span className="font-mono text-xs px-2.5 py-1 rounded bg-brand-50 text-brand-800 font-bold">
                O(mn) Time & Space
              </span>
            </div>

            <p className="text-xs text-ink-muted leading-relaxed">
              Levenshtein Distance quantifies the minimum cost to transform string A into string B through primitive atomic operations: insertion, deletion, and substitution of single characters.
            </p>

            <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200 font-mono text-xs space-y-2">
              <p className="font-semibold text-brand-900">Recurrence Formulation:</p>
              <div className="p-2.5 rounded-lg bg-white border border-gray-200 leading-relaxed text-ink">
                dp[i][j] = i &nbsp;&nbsp; if j == 0; &nbsp;&nbsp; dp[i][j] = j &nbsp;&nbsp; if i == 0<br />
                if s1[i-1] == s2[j-1]: dp[i-1][j-1]<br />
                else: 1 + min(<br />
                &nbsp;&nbsp;dp[i-1][j], &nbsp;&nbsp;&nbsp; // deletion from s1<br />
                &nbsp;&nbsp;dp[i][j-1], &nbsp;&nbsp;&nbsp; // insertion into s1<br />
                &nbsp;&nbsp;dp[i-1][j-1] &nbsp; // substitution<br />
                )
              </div>
            </div>

            <div className="text-xs space-y-2 text-ink-muted">
              <h3 className="font-semibold text-ink">Complexity Analysis:</h3>
              <ul className="list-disc pl-5 space-y-1">
                <li><strong>Time Complexity:</strong> O(m × n). The table is populated row by row with 3 subproblem lookups per cell.</li>
                <li><strong>Space Complexity:</strong> O(m × n) allowing full backtrace alignment path reconstruction.</li>
              </ul>
            </div>
          </div>

        </div>

        {/* LIVE EMPIRICAL BENCHMARK SECTION */}
        <div className="bg-white rounded-3xl p-8 border border-gray-200 shadow-card">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between pb-6 border-b border-gray-100 gap-4">
            <div>
              <h3 className="text-lg font-bold text-ink flex items-center gap-2">
                <LineChartIcon className="w-5 h-5 text-brand-700" />
                <span>Live Empirical Benchmark Curve</span>
              </h3>
              <p className="text-xs text-ink-muted mt-0.5">
                Actual execution times measured with Python <code className="font-mono bg-gray-100 px-1 py-0.5 rounded text-ink">time.perf_counter()</code> across increasing string lengths.
              </p>
            </div>

            <button
              onClick={fetchBenchmarks}
              disabled={benchmarking}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-semibold shadow-sm transition disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5" />
              <span>{benchmarking ? 'Benchmarking...' : 'Re-Run Live Benchmark'}</span>
            </button>
          </div>

          <div className="mt-6 grid grid-cols-1 lg:grid-cols-3 gap-8 items-center">
            
            {/* Chart */}
            <div className="lg:col-span-2 h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={benchmarkData} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
                  <XAxis dataKey="length" label={{ value: 'Input Length (chars)', position: 'insideBottom', offset: -5, fontSize: 11 }} tick={{ fontSize: 11 }} />
                  <YAxis label={{ value: 'Time (ms)', angle: -90, position: 'insideLeft', fontSize: 11 }} tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{ borderRadius: '12px', border: '1px solid #E2E8F0', fontSize: '12px' }}
                    formatter={(val) => [`${val} ms`, 'Runtime']}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                  <Line type="monotone" dataKey="lcs_time_ms" name="LCS DP (ms)" stroke="#027E6F" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="levenshtein_time_ms" name="Levenshtein DP (ms)" stroke="#10B981" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* Benchmark Data Table */}
            <div className="bg-gray-50 rounded-2xl p-5 border border-gray-200/80 overflow-x-auto text-xs">
              <h4 className="font-bold text-ink mb-3">Empirical Measurements</h4>
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-gray-200 text-gray-400 font-semibold text-[11px]">
                    <th className="pb-2">Length</th>
                    <th className="pb-2">Matrix Cells</th>
                    <th className="pb-2 text-brand-800">LCS (ms)</th>
                    <th className="pb-2 text-emerald-800">Levenshtein</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200/60 font-mono text-[11px]">
                  {benchmarkData.map((row, idx) => (
                    <tr key={idx} className="hover:bg-white/60">
                      <td className="py-2 font-bold text-ink">{row.length}</td>
                      <td className="py-2 text-gray-500">{row.matrix_cells.toLocaleString()}</td>
                      <td className="py-2 text-brand-800 font-semibold">{row.lcs_time_ms}</td>
                      <td className="py-2 text-emerald-800 font-semibold">{row.levenshtein_time_ms}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

          </div>
        </div>

        {/* INTERACTIVE DP MATRIX SANDBOX */}
        <div className="bg-white rounded-3xl p-8 border border-gray-200 shadow-card space-y-6">
          <div className="border-b border-gray-100 pb-4">
            <h3 className="text-lg font-bold text-ink flex items-center gap-2">
              <Table className="w-5 h-5 text-brand-700" />
              <span>Interactive Dynamic Programming Matrix Sandbox</span>
            </h3>
            <p className="text-xs text-ink-muted mt-1">
              Test short strings (up to 15 characters) to inspect the 2D DP matrix values and backtrack path in real-time.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-semibold text-ink block mb-1">String 1 (s1):</label>
              <input
                type="text"
                maxLength={15}
                value={testStr1}
                onChange={(e) => setTestStr1(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-gray-200 text-sm font-mono focus:border-brand-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="text-xs font-semibold text-ink block mb-1">String 2 (s2):</label>
              <input
                type="text"
                maxLength={15}
                value={testStr2}
                onChange={(e) => setTestStr2(e.target.value)}
                className="w-full p-2.5 rounded-xl border border-gray-200 text-sm font-mono focus:border-brand-600 focus:outline-none"
              />
            </div>
          </div>

          <button
            onClick={handleRunTest}
            disabled={testLoading || !testStr1.trim() || !testStr2.trim()}
            className="px-6 py-2.5 rounded-xl bg-brand-700 hover:bg-brand-800 text-white text-xs font-semibold transition flex items-center gap-2"
          >
            <Sparkles className="w-4 h-4" />
            <span>Generate DP Matrices</span>
          </button>

          {testResult && (
            <div className="space-y-6 pt-4 border-t border-gray-100">
              <DPTableVisualizer
                data={testResult.dp_lcs_visualization}
                title={`LCS Table for "${testStr1}" vs "${testStr2}"`}
                type="lcs"
              />
              <DPTableVisualizer
                data={testResult.dp_lev_visualization}
                title={`Levenshtein Table for "${testStr1}" vs "${testStr2}"`}
                type="levenshtein"
              />
            </div>
          )}
        </div>

        {/* COMPLETE DAA & HYBRID NLP ALGORITHM SPECIFICATION TABLE */}
        <div className="bg-white rounded-3xl p-8 border border-gray-200 shadow-card space-y-5">
          <div className="border-b border-gray-100 pb-4">
            <h3 className="text-lg font-bold text-ink flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-brand-700" />
              <span>Algorithmic & NLP Architecture Reference (DAA vs AI-Assisted Processing)</span>
            </h3>
            <p className="text-xs text-ink-muted mt-1">
              Formal specification separating classical Design & Analysis of Algorithms (DAA) implementations from statistical NLP and optional LLM services.
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-gray-200 text-gray-500 uppercase tracking-wider text-[11px]">
                  <th className="py-3 pr-4">Algorithm / Engine</th>
                  <th className="py-3 pr-4">Class</th>
                  <th className="py-3 pr-4">Time Complexity</th>
                  <th className="py-3 pr-4">Space Complexity</th>
                  <th className="py-3 pr-4">Input / Output</th>
                  <th className="py-3">Where Used in TextWise</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 text-ink-muted">
                <tr>
                  <td className="py-3 pr-4 font-semibold text-ink">Character & Token LCS</td>
                  <td className="py-3 pr-4">Classical DAA (DP)</td>
                  <td className="py-3 pr-4 font-mono">O(m × n)</td>
                  <td className="py-3 pr-4 font-mono">O(m × n)</td>
                  <td className="py-3 pr-4">Two strings/token lists → LCS length, subsequence & DP matrix</td>
                  <td className="py-3">Similarity Check, Plagiarism Checker, Algorithm Analysis</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-semibold text-ink">Levenshtein Edit Distance</td>
                  <td className="py-3 pr-4">Classical DAA (DP)</td>
                  <td className="py-3 pr-4 font-mono">O(m × n)</td>
                  <td className="py-3 pr-4 font-mono">O(m × n)</td>
                  <td className="py-3 pr-4">Two strings → min edit distance & operation traceback</td>
                  <td className="py-3">Similarity Check, Plagiarism Checker</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-semibold text-ink">Jaccard & N-Gram Shingles</td>
                  <td className="py-3 pr-4">Classical DAA (Set)</td>
                  <td className="py-3 pr-4 font-mono">O(m + n)</td>
                  <td className="py-3 pr-4 font-mono">O(m + n)</td>
                  <td className="py-3 pr-4">Token/shingle sets → overlap ratio & shared set</td>
                  <td className="py-3">Similarity Check, Plagiarism Checker</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-semibold text-ink">SequenceMatcher Diff Block</td>
                  <td className="py-3 pr-4">Classical DAA (Matching)</td>
                  <td className="py-3 pr-4 font-mono">O(n²) worst / O(n) avg</td>
                  <td className="py-3 pr-4 font-mono">O(n)</td>
                  <td className="py-3 pr-4">Two token sequences → verbatim blocks & aligned diffs</td>
                  <td className="py-3">Plagiarism Checker, Paraphraser, AI Humanizer</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-semibold text-ink">TF-IDF Cosine + WordNet Alignment</td>
                  <td className="py-3 pr-4">IR / Semantic NLP</td>
                  <td className="py-3 pr-4 font-mono">O(S_A · S_B · L)</td>
                  <td className="py-3 pr-4 font-mono">O(V + S_A · S_B)</td>
                  <td className="py-3 pr-4">Sentence pairs → TF-IDF cosine & synonym similarity</td>
                  <td className="py-3">Plagiarism Checker (paraphrase & reorder detection)</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-semibold text-ink">Hybrid Grammar Engine</td>
                  <td className="py-3 pr-4">NLP + Rules (+ Optional LLM)</td>
                  <td className="py-3 pr-4 font-mono">O(N + R)</td>
                  <td className="py-3 pr-4 font-mono">O(N)</td>
                  <td className="py-3 pr-4">Document text → non-overlapping issues & exact offsets</td>
                  <td className="py-3">Grammar Checker</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-semibold text-ink">14-Feature Linguistic Analyzer</td>
                  <td className="py-3 pr-4">Statistical NLP</td>
                  <td className="py-3 pr-4 font-mono">O(N)</td>
                  <td className="py-3 pr-4 font-mono">O(N)</td>
                  <td className="py-3 pr-4">Text → entropy, burstiness, TTR, sentence & paragraph stats</td>
                  <td className="py-3">AI Writing Detector</td>
                </tr>
                <tr>
                  <td className="py-3 pr-4 font-semibold text-ink">Context-Aware Style Rewriter</td>
                  <td className="py-3 pr-4">NLP Transform (+ Optional LLM)</td>
                  <td className="py-3 pr-4 font-mono">O(N)</td>
                  <td className="py-3 pr-4 font-mono">O(N)</td>
                  <td className="py-3 pr-4">Text + style + seed → rewritten text & quality metrics</td>
                  <td className="py-3">AI Humanizer, Paraphraser</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

      </main>
    </div>
  );
}
