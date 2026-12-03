import React, { useState, useRef } from 'react';
import { UploadCloud, FileText, AlertCircle, X, Check, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';

export default function FileUploadModal({ isOpen, onClose, onTextExtracted, title = "Upload Document" }) {
  const { addToast } = useToast();
  const [dragActive, setDragActive] = useState(false);
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);

  if (!isOpen) return null;

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelected(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFileSelected(e.target.files[0]);
    }
  };

  const handleFileSelected = (selectedFile) => {
    setError(null);
    const validExtensions = ['txt', 'docx', 'pdf'];
    const ext = selectedFile.name.split('.').pop().toLowerCase();

    if (!validExtensions.includes(ext)) {
      setError(`Unsupported file type .${ext}. Please upload a TXT, DOCX, or PDF document.`);
      setFile(null);
      return;
    }

    if (selectedFile.size > 5 * 1024 * 1024) {
      setError('File exceeds 5MB limit. Please choose a smaller document.');
      setFile(null);
      return;
    }

    setFile(selectedFile);
  };

  const handleUpload = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);

    try {
      const data = await api.tools.extractFileText(file);
      addToast(`Extracted ${data.word_count} words from ${file.name}`, 'success');
      onTextExtracted(data.text, file.name);
      onClose();
    } catch (err) {
      setError(err.message || 'Failed to extract text from document.');
      addToast(err.message || 'File processing failed', 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm animate-in fade-in duration-150">
      <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-gray-100 relative">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 p-1.5 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100 transition"
        >
          <X className="w-5 h-5" />
        </button>

        <h3 className="text-lg font-bold text-ink mb-1 flex items-center gap-2">
          <UploadCloud className="w-5 h-5 text-brand-700" />
          <span>{title}</span>
        </h3>
        <p className="text-xs text-ink-muted mb-4">
          Upload a document to import text. Max 1,000 words. Supported formats: TXT, DOCX, PDF.
        </p>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-start gap-2">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div
          onDragEnter={handleDrag}
          onDragOver={handleDrag}
          onDragLeave={handleDrag}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-200 ${
            dragActive
              ? 'border-brand-600 bg-brand-50/50'
              : 'border-gray-200 hover:border-brand-500 hover:bg-gray-50/50'
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".txt,.docx,.pdf"
            onChange={handleChange}
            className="hidden"
          />

          <div className="w-12 h-12 rounded-full bg-brand-50 text-brand-700 flex items-center justify-center mx-auto mb-3">
            <UploadCloud className="w-6 h-6" />
          </div>

          <p className="text-sm font-semibold text-ink">
            {file ? file.name : 'Click to select or drag & drop'}
          </p>
          <p className="text-xs text-gray-400 mt-1">
            {file ? `${(file.size / 1024).toFixed(1)} KB` : 'TXT, DOCX, or PDF (up to 5MB)'}
          </p>
        </div>

        <div className="mt-6 flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-xl text-sm font-medium text-gray-600 hover:bg-gray-100 transition"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={!file || loading}
            onClick={handleUpload}
            className="flex items-center gap-2 px-5 py-2 rounded-xl text-sm font-medium bg-brand-700 text-white hover:bg-brand-800 disabled:opacity-50 transition shadow-sm"
          >
            {loading && <Loader2 className="w-4 h-4 animate-spin" />}
            <span>{loading ? 'Extracting...' : 'Import Text'}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
