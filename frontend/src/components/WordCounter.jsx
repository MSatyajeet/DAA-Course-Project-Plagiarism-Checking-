import React from 'react';

export function countWords(text) {
  if (!text) return 0;
  const matches = text.match(/\b\w+(?:'\w+)?\b/g);
  return matches ? matches.length : 0;
}

export default function WordCounter({ text = '', maxWords = 1000, className = '' }) {
  const wordCount = countWords(text);
  const charCount = text ? text.length : 0;
  const isNearLimit = wordCount >= maxWords * 0.9 && wordCount <= maxWords;
  const isOverLimit = wordCount > maxWords;

  let badgeColor = 'text-gray-500 bg-gray-50';
  if (isOverLimit) {
    badgeColor = 'text-rose-600 bg-rose-50 font-semibold animate-pulse';
  } else if (isNearLimit) {
    badgeColor = 'text-amber-600 bg-amber-50 font-medium';
  }

  return (
    <div className={`flex items-center gap-3 text-xs ${className}`}>
      <span className="text-gray-400">
        {charCount.toLocaleString()} {charCount === 1 ? 'char' : 'chars'}
      </span>
      <span className={`px-2 py-0.5 rounded-full border border-gray-100 ${badgeColor}`}>
        {wordCount.toLocaleString()} / {maxWords.toLocaleString()} words
      </span>
      {isOverLimit && (
        <span className="text-rose-600 font-medium text-[11px]">
          ({(wordCount - maxWords)} words over limit)
        </span>
      )}
    </div>
  );
}
