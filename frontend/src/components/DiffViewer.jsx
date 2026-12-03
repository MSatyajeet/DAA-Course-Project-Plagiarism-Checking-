import React from 'react';

export default function DiffViewer({ segments = [], emptyMessage = "No content to compare." }) {
  if (!segments || segments.length === 0) {
    return <p className="text-gray-400 text-sm italic">{emptyMessage}</p>;
  }

  return (
    <div className="leading-relaxed text-sm text-ink whitespace-pre-wrap break-words">
      {segments.map((seg, idx) => {
        if (seg.type === 'match') {
          return (
            <span
              key={idx}
              className="bg-emerald-100/70 text-emerald-950 px-1 py-0.5 rounded transition-colors"
              title="Matching text"
            >
              {seg.text}{' '}
            </span>
          );
        } else if (seg.type === 'deleted') {
          return (
            <span
              key={idx}
              className="bg-rose-100 text-rose-900 line-through px-1 py-0.5 rounded transition-colors"
              title="Removed or replaced text"
            >
              {seg.text}{' '}
            </span>
          );
        } else if (seg.type === 'inserted') {
          return (
            <span
              key={idx}
              className="bg-teal-100 text-teal-950 font-medium px-1 py-0.5 rounded transition-colors"
              title="Inserted or rewritten text"
            >
              {seg.text}{' '}
            </span>
          );
        }
        return <span key={idx}>{seg.text}{' '}</span>;
      })}
    </div>
  );
}
