import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import {
  History as HistoryIcon,
  Trash2,
  ExternalLink,
  Calendar,
  Layers,
  FileText,
  AlertCircle,
  X,
  Download,
  Filter,
} from 'lucide-react';

export default function History() {
  const { addToast } = useToast();

  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [filterType, setFilterType] = useState('');
  const [showClearConfirm, setShowClearConfirm] = useState(false);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const data = await api.history.list(filterType);
      setRecords(data);
    } catch (err) {
      addToast(err.message || 'Failed to load comparison history', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, [filterType]);

  const handleDelete = async (id, e) => {
    e.stopPropagation();
    try {
      await api.history.delete(id);
      setRecords((prev) => prev.filter((r) => r.id !== id));
      if (selectedRecord?.id === id) setSelectedRecord(null);
      addToast('Comparison record deleted', 'success');
    } catch (err) {
      addToast('Failed to delete record', 'error');
    }
  };

  const handleClearAll = async () => {
    try {
      await api.history.clearAll();
      setRecords([]);
      setSelectedRecord(null);
      setShowClearConfirm(false);
      addToast('All comparison history cleared', 'success');
    } catch (err) {
      addToast('Failed to clear history', 'error');
    }
  };

  const handleOpenDetail = async (id) => {
    try {
      const detail = await api.history.getDetail(id);
      setSelectedRecord(detail);
    } catch (err) {
      addToast('Failed to load record details', 'error');
    }
  };

  return (
    <div className="min-h-screen bg-[#F8FAF9] py-10">
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-gray-200">
          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-ink flex items-center gap-2.5">
              <HistoryIcon className="w-7 h-7 text-brand-700" />
              <span>Comparison History</span>
            </h1>
            <p className="text-xs sm:text-sm text-ink-muted mt-1">
              Review your saved document similarity checks and plagiarism comparison reports.
            </p>
          </div>

          <div className="flex items-center gap-3">
            {/* Filter */}
            <div className="flex items-center gap-1.5 bg-white border border-gray-200 rounded-xl px-3 py-1.5 text-xs text-ink">
              <Filter className="w-3.5 h-3.5 text-gray-400" />
              <select
                value={filterType}
                onChange={(e) => setFilterType(e.target.value)}
                className="bg-transparent border-none text-xs focus:outline-none cursor-pointer"
              >
                <option value="">All Tools</option>
                <option value="similarity-check">Similarity Check</option>
                <option value="plagiarism-check">Plagiarism Check</option>
                <option value="paraphraser">Paraphraser</option>
                <option value="ai-humanizer">AI Humanizer</option>
              </select>
            </div>

            {records.length > 0 && (
              <button
                onClick={() => setShowClearConfirm(true)}
                className="px-3.5 py-1.5 rounded-xl border border-rose-200 text-rose-600 hover:bg-rose-50 text-xs font-semibold transition flex items-center gap-1.5"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Clear History</span>
              </button>
            )}
          </div>
        </div>

        {/* Content Table / Cards */}
        {loading ? (
          <div className="text-center py-20 text-xs text-ink-muted">
            <div className="w-6 h-6 border-2 border-brand-700/30 border-t-brand-700 rounded-full animate-spin mx-auto mb-2" />
            Loading comparison history...
          </div>
        ) : records.length === 0 ? (
          <div className="bg-white rounded-3xl p-12 text-center border border-gray-200 shadow-sm max-w-lg mx-auto">
            <div className="w-12 h-12 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center mx-auto mb-3">
              <HistoryIcon className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-ink">No Saved Records Found</h3>
            <p className="text-xs text-ink-muted mt-1 mb-6">
              When comparing documents in Similarity Check or Plagiarism Check, check "Save to History" to archive your scores here.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {records.map((rec) => (
              <div
                key={rec.id}
                onClick={() => handleOpenDetail(rec.id)}
                className="bg-white rounded-3xl p-6 border border-gray-200/90 shadow-sm hover:shadow-card-hover hover:border-brand-300 transition-all cursor-pointer flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-50 text-brand-800 border border-emerald-100 uppercase tracking-wider">
                      {rec.tool_type.replace('-', ' ')}
                    </span>
                    <button
                      onClick={(e) => handleDelete(rec.id, e)}
                      title="Delete record"
                      className="p-1 rounded-lg text-gray-400 hover:text-rose-600 hover:bg-rose-50 transition"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>

                  <h3 className="text-base font-bold text-ink truncate mb-1">
                    {rec.title || 'Untitled Comparison'}
                  </h3>

                  <div className="flex items-baseline gap-2 mb-3">
                    <span className="text-2xl font-extrabold text-brand-700">
                      {rec.similarity_score !== null ? `${rec.similarity_score}%` : '—'}
                    </span>
                    <span className="text-xs text-ink-muted">similarity score</span>
                  </div>

                  <div className="p-3 rounded-xl bg-gray-50 border border-gray-100 text-xs text-ink-muted space-y-1.5 mb-3 font-sans">
                    <p className="line-clamp-2">
                      <strong className="text-ink">Doc A:</strong> {rec.doc1_excerpt || 'No preview'}
                    </p>
                    <p className="line-clamp-2">
                      <strong className="text-ink">Doc B:</strong> {rec.doc2_excerpt || 'No preview'}
                    </p>
                  </div>
                </div>

                <div className="pt-3 border-t border-gray-100 flex items-center justify-between text-xs text-gray-400">
                  <span className="flex items-center gap-1 text-[11px]">
                    <Calendar className="w-3.5 h-3.5" />
                    {new Date(rec.created_at).toLocaleDateString(undefined, {
                      month: 'short',
                      day: 'numeric',
                      year: 'numeric',
                    })}
                  </span>
                  <span className="text-brand-700 font-semibold flex items-center gap-1 hover:underline">
                    <span>View Details</span>
                    <ExternalLink className="w-3.5 h-3.5" />
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Record Detail Modal */}
        {selectedRecord && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm animate-in fade-in duration-150">
            <div className="bg-white rounded-3xl max-w-2xl w-full p-6 sm:p-8 shadow-2xl border border-gray-100 relative max-h-[85vh] overflow-y-auto">
              <button
                onClick={() => setSelectedRecord(null)}
                className="absolute top-5 right-5 p-1.5 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100 transition"
              >
                <X className="w-5 h-5" />
              </button>

              <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-emerald-50 text-brand-800 border border-emerald-100 uppercase tracking-wider">
                {selectedRecord.tool_type.replace('-', ' ')}
              </span>

              <h2 className="text-xl font-bold text-ink mt-2">
                {selectedRecord.title || 'Untitled Comparison'}
              </h2>

              <p className="text-xs text-gray-400 mt-0.5">
                Saved on {new Date(selectedRecord.created_at).toLocaleString()}
              </p>

              <div className="my-5 p-4 rounded-2xl bg-brand-50/70 border border-brand-100 flex items-center justify-between">
                <div>
                  <span className="text-xs text-brand-800 font-medium">Calculated Similarity Score</span>
                  <div className="text-3xl font-extrabold text-brand-900">
                    {selectedRecord.similarity_score !== null ? `${selectedRecord.similarity_score}%` : 'N/A'}
                  </div>
                </div>
              </div>

              <div className="space-y-4 text-xs">
                <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200">
                  <h4 className="font-bold text-ink mb-1">Document A Excerpt:</h4>
                  <p className="text-ink-muted leading-relaxed font-sans">
                    {selectedRecord.doc1_excerpt || 'No excerpt available.'}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200">
                  <h4 className="font-bold text-ink mb-1">Document B Excerpt:</h4>
                  <p className="text-ink-muted leading-relaxed font-sans">
                    {selectedRecord.doc2_excerpt || 'No excerpt available.'}
                  </p>
                </div>

                {selectedRecord.algorithm_metrics_json && (
                  <div className="p-4 rounded-2xl bg-gray-50 border border-gray-200 font-mono text-[11px]">
                    <h4 className="font-bold text-ink mb-1 font-sans text-xs">Algorithm Breakdown JSON:</h4>
                    <pre className="text-gray-600 overflow-x-auto whitespace-pre-wrap">
                      {selectedRecord.algorithm_metrics_json}
                    </pre>
                  </div>
                )}
              </div>

              <div className="mt-6 pt-4 border-t border-gray-100 flex items-center justify-end gap-3">
                <button
                  onClick={() => setSelectedRecord(null)}
                  className="px-5 py-2 rounded-xl text-xs font-semibold bg-gray-100 hover:bg-gray-200 text-ink transition"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Clear All Confirmation Modal */}
        {showClearConfirm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm">
            <div className="bg-white rounded-2xl max-w-sm w-full p-6 shadow-2xl border border-gray-100 text-center">
              <div className="w-12 h-12 rounded-full bg-rose-50 text-rose-600 flex items-center justify-center mx-auto mb-3">
                <Trash2 className="w-6 h-6" />
              </div>
              <h3 className="text-base font-bold text-ink">Clear All Saved History?</h3>
              <p className="text-xs text-ink-muted mt-1 mb-6">
                This action will permanently delete all your saved comparison records. This cannot be undone.
              </p>
              <div className="flex items-center justify-center gap-3">
                <button
                  onClick={() => setShowClearConfirm(false)}
                  className="px-4 py-2 rounded-xl text-xs font-semibold text-gray-600 hover:bg-gray-100 transition"
                >
                  Cancel
                </button>
                <button
                  onClick={handleClearAll}
                  className="px-4 py-2 rounded-xl text-xs font-semibold bg-rose-600 hover:bg-rose-700 text-white transition shadow-sm"
                >
                  Confirm Delete All
                </button>
              </div>
            </div>
          </div>
        )}

      </main>
    </div>
  );
}
