import React from 'react';
import { Link } from 'react-router-dom';
import {
  GitCompare,
  Files,
  SpellCheck,
  RefreshCw,
  ScanEye,
  Wand2,
  ArrowRight,
  CheckCircle2,
} from 'lucide-react';

const toolGuides = [
  {
    name: '1. Document Similarity Checker',
    path: '/similarity-check',
    icon: GitCompare,
    summary: 'Calculates mathematical alignment using exact Dynamic Programming matrices.',
    steps: [
      'Tokenizes and normalizes input according to your case and whitespace preferences.',
      'Computes Longest Common Subsequence (LCS) matrix dp[m+1][n+1] in O(mn) time.',
      'Computes Levenshtein Edit Distance matrix calculating exact costs for insertions, deletions, and substitutions.',
      'Calculates set-theoretic Jaccard similarity across unique token vocabularies.',
      'Extracts visual DP table for educational exploration and measures execution time in milliseconds.'
    ]
  },
  {
    name: '2. Plagiarism Checker',
    path: '/plagiarism-check',
    icon: Files,
    summary: 'Side-by-side document comparison identifying identical and paraphrased text segments.',
    steps: [
      'Accepts two full documents (up to 1,000 words each) via text input or file upload.',
      'Runs SequenceMatcher block extraction to pinpoint identical multi-word phrases.',
      'Highlights verbatim matches in pale green and inserted/deleted text in contrasting badges.',
      'Provides a downloadable audit report summarizing percentage overlap and matched phrases.'
    ]
  },
  {
    name: '3. Grammar Checker',
    path: '/grammar-check',
    icon: SpellCheck,
    summary: 'Rule-based and orthographic proofreading engine for instant writing improvements.',
    steps: [
      'Scans text for common misspellings using standard English dictionaries.',
      'Applies contextual regex patterns for subject-verb agreement (e.g. he are → he is).',
      'Flags punctuation mistakes such as double periods or spaces before commas.',
      'Highlights wordy, cliché phrases and suggests concise alternatives (e.g. in order to → to).',
      'Allows accepting individual suggestions or one-click Accept All to produce clean text.'
    ]
  },
  {
    name: '4. Paraphraser Tool',
    path: '/paraphraser',
    icon: RefreshCw,
    summary: 'Rewrites text across 5 distinct tonal modes preserving factual accuracy.',
    steps: [
      'Choose from Standard, Fluency, Formal, Simple, or Creative modes.',
      'Replaces verbose clauses with precise vocabulary while preserving numbers and dates.',
      'Generates a side-by-side comparison with highlighted changed words.',
      'Provides instant one-click copy and text file download.'
    ]
  },
  {
    name: '5. AI Writing Detector',
    path: '/ai-detector',
    icon: ScanEye,
    summary: 'Inspects sentence-level predictability, perplexity index, and burstiness distributions.',
    steps: [
      'Computes character entropy and lexical diversity as an empirical perplexity proxy.',
      'Evaluates burstiness (standard deviation of sentence lengths relative to mean length).',
      'Flags monotonous, formulaic sentences typical of synthetic generation.',
      'Displays a clear uncertainty disclaimer explaining the probabilistic nature of statistical heuristics.'
    ]
  },
  {
    name: '6. AI Humanizer',
    path: '/ai-humanizer',
    icon: Wand2,
    summary: 'Transforms robotic prose into organic human cadence and rhythm.',
    steps: [
      'Select from Natural Flow, Conversational, Crystal Clear, or Professional styles.',
      'Adjusts mechanical transition phrases (e.g., Furthermore, In conclusion).',
      'Varies clause lengths to simulate natural human breathing rhythms.',
      'Displays side-by-side diff highlighting all altered words.'
    ]
  }
];

export default function HowItWorks() {
  return (
    <div className="min-h-screen bg-[#F8FAF9] py-12">
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-12">
        
        <div className="text-center space-y-3">
          <h1 className="text-3xl sm:text-4xl font-extrabold text-ink tracking-tight">
            How TextWise Works
          </h1>
          <p className="text-sm text-ink-muted max-w-2xl mx-auto">
            A comprehensive breakdown of the internal mechanisms, algorithmic logic, and workflows behind all six writing tools.
          </p>
        </div>

        <div className="space-y-8">
          {toolGuides.map((guide, idx) => {
            const Icon = guide.icon;
            return (
              <div
                key={idx}
                className="bg-white rounded-3xl p-7 border border-gray-200 shadow-sm space-y-4"
              >
                <div className="flex items-center justify-between pb-3 border-b border-gray-100">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-brand-50 text-brand-700 flex items-center justify-center">
                      <Icon className="w-5 h-5" />
                    </div>
                    <div>
                      <h3 className="text-base font-bold text-ink">{guide.name}</h3>
                      <p className="text-xs text-ink-muted">{guide.summary}</p>
                    </div>
                  </div>

                  <Link
                    to={guide.path}
                    className="hidden sm:flex items-center gap-1 text-xs font-semibold text-brand-700 hover:underline"
                  >
                    <span>Open</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>

                <div className="space-y-2 text-xs text-ink-muted">
                  <h4 className="font-semibold text-ink">How it processes data:</h4>
                  <ul className="space-y-1.5 pl-2">
                    {guide.steps.map((step, sIdx) => (
                      <li key={sIdx} className="flex items-start gap-2">
                        <CheckCircle2 className="w-3.5 h-3.5 text-brand-600 shrink-0 mt-0.5" />
                        <span>{step}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            );
          })}
        </div>

      </main>
    </div>
  );
}
