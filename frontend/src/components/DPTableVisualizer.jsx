import React, { useState } from 'react';
import { Table, Info, Sparkles } from 'lucide-react';

export default function DPTableVisualizer({ data, title = "Dynamic Programming Matrix Visualizer", type = "lcs" }) {
  if (!data || !data.rows || data.rows.length === 0) return null;

  const [hoveredCell, setHoveredCell] = useState(null);

  const { col_labels, rows, displayed_s1, displayed_s2, s1_truncated, s2_truncated } = data;

  return (
    <div className="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm mt-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-gray-100 gap-2">
        <div className="flex items-center gap-2">
          <div className="p-2 rounded-lg bg-brand-50 text-brand-700">
            <Table className="w-5 h-5" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-ink">{title}</h4>
            <p className="text-xs text-ink-muted">
              {type === 'lcs' ? 'LCS recurrence table with traceback path highlighted' : 'Levenshtein edit distance DP matrix with optimal alignment'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-4 text-xs">
          <div className="flex items-center gap-1.5">
            <span className="w-3.5 h-3.5 rounded bg-brand-500/20 border border-brand-500 inline-block"></span>
            <span className="text-ink-muted">Traceback Path</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-3.5 h-3.5 rounded bg-gray-50 border border-gray-200 inline-block"></span>
            <span className="text-ink-muted">DP Cell</span>
          </div>
        </div>
      </div>

      {(s1_truncated || s2_truncated) && (
        <div className="mt-3 p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-center gap-2">
          <Info className="w-4 h-4 text-amber-700 shrink-0" />
          <span>
            Displaying the first {data.displayed_s1?.length || 25} characters for matrix readability. Full DP calculation operates on the entire input.
          </span>
        </div>
      )}

      {/* Interactive Matrix Grid */}
      <div className="overflow-x-auto mt-4 pb-2">
        <table className="border-collapse text-center text-xs font-mono mx-auto">
          <thead>
            <tr>
              <th className="p-2 border border-gray-200 bg-gray-100/70 font-semibold text-gray-500 min-w-[34px]">
                s1 \ s2
              </th>
              {col_labels.map((colChar, cIdx) => (
                <th
                  key={`col-${cIdx}`}
                  className="p-2 border border-gray-200 bg-brand-50/60 font-bold text-brand-800 min-w-[34px]"
                >
                  {colChar === ' ' ? '␣' : colChar}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, rIdx) => (
              <tr key={`row-${rIdx}`}>
                <th className="p-2 border border-gray-200 bg-brand-50/60 font-bold text-brand-800 min-w-[34px]">
                  {row.row_label === ' ' ? '␣' : row.row_label}
                </th>
                {row.cells.map((cell, cIdx) => {
                  const isHovered = hoveredCell && hoveredCell.r === rIdx && hoveredCell.c === cIdx;
                  return (
                    <td
                      key={`cell-${rIdx}-${cIdx}`}
                      onMouseEnter={() => setHoveredCell({ r: rIdx, c: cIdx, val: cell.value, isPath: cell.is_path })}
                      onMouseLeave={() => setHoveredCell(null)}
                      className={`p-2 border border-gray-200 transition-colors duration-150 min-w-[34px] cursor-default ${
                        cell.is_path
                          ? 'bg-brand-500/20 text-brand-900 font-bold border-brand-400'
                          : 'bg-white hover:bg-gray-100 text-gray-600'
                      }`}
                    >
                      {cell.value}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {hoveredCell && (
        <div className="mt-3 pt-3 border-t border-gray-100 text-xs text-ink-muted flex items-center justify-between">
          <span>
            Inspecting Cell: <strong>dp[{hoveredCell.r}][{hoveredCell.c}] = {hoveredCell.val}</strong>
          </span>
          <span className={hoveredCell.isPath ? 'text-brand-700 font-semibold' : 'text-gray-400'}>
            {hoveredCell.isPath ? '✓ Part of optimal traceback path' : 'Explored DP state'}
          </span>
        </div>
      )}
    </div>
  );
}
