import React from 'react';
import { Shield, Lock, EyeOff, Server, Database, CheckCircle2 } from 'lucide-react';

export default function Privacy() {
  return (
    <div className="min-h-screen bg-[#F8FAF9] py-12">
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
        
        <div className="text-center space-y-3">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-brand-700 text-xs font-semibold">
            <Shield className="w-3.5 h-3.5" />
            <span>Data Protection & Transparency</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-ink tracking-tight">
            Privacy Policy & Data Security
          </h1>
          <p className="text-sm text-ink-muted max-w-2xl mx-auto">
            Clear, uncompromising commitments on how TextWise handles your texts, accounts, and comparisons.
          </p>
        </div>

        {/* Guarantees Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 text-xs">
          <div className="bg-white p-6 rounded-3xl border border-gray-200 shadow-sm text-center space-y-2">
            <div className="w-10 h-10 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center mx-auto">
              <EyeOff className="w-5 h-5" />
            </div>
            <strong className="text-sm font-bold text-ink block">Zero Retention Default</strong>
            <p className="text-ink-muted leading-relaxed">
              Texts submitted for similarity, grammar, or humanization are processed in volatile memory and discarded immediately upon response.
            </p>
          </div>

          <div className="bg-white p-6 rounded-3xl border border-gray-200 shadow-sm text-center space-y-2">
            <div className="w-10 h-10 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center mx-auto">
              <Lock className="w-5 h-5" />
            </div>
            <strong className="text-sm font-bold text-ink block">No Model Training</strong>
            <p className="text-ink-muted leading-relaxed">
              Your writing is never used to train, fine-tune, or calibrate artificial intelligence models or linguistic corpora.
            </p>
          </div>

          <div className="bg-white p-6 rounded-3xl border border-gray-200 shadow-sm text-center space-y-2">
            <div className="w-10 h-10 rounded-2xl bg-brand-50 text-brand-700 flex items-center justify-center mx-auto">
              <Database className="w-5 h-5" />
            </div>
            <strong className="text-sm font-bold text-ink block">Isolated History</strong>
            <p className="text-ink-muted leading-relaxed">
              Saved comparisons are strictly partitioned by authenticated user ID. No user can view or query another user's records.
            </p>
          </div>
        </div>

        {/* In-depth details */}
        <div className="bg-white rounded-3xl p-8 border border-gray-200 shadow-sm space-y-6 text-xs sm:text-sm text-ink-muted leading-relaxed">
          <section className="space-y-2">
            <h2 className="text-base font-bold text-ink">1. Processing Architecture</h2>
            <p>
              The core DAA Similarity and Plagiarism algorithms (LCS, Levenshtein, Jaccard) execute locally on the TextWise backend server using native Python. Text never leaves the server during standard similarity computations.
            </p>
          </section>

          <section className="space-y-2">
            <h2 className="text-base font-bold text-ink">2. Optional External AI Services</h2>
            <p>
              For Grammar Verification and AI Humanizing, if a server administrator has configured an external API key (such as OpenAI or Google Gemini), text is transmitted securely over HTTPS to the designated API provider for the sole purpose of generating the analysis or rewrite. When unconfigured, TextWise operates entirely locally.
            </p>
          </section>

          <section className="space-y-2">
            <h2 className="text-base font-bold text-ink">3. User Authentication & Password Hashing</h2>
            <p>
              Passwords are cryptographically hashed using native <strong>bcrypt</strong> with salt. TextWise never stores plaintext passwords. JWT tokens are signed using standard HMAC SHA-256 and expire after 24 hours.
            </p>
          </section>

          <section className="space-y-2">
            <h2 className="text-base font-bold text-ink">4. User Rights & Data Deletion</h2>
            <p>
              You maintain complete ownership of your data. At any time, authenticated users can delete individual comparison records or wipe their entire history via the History dashboard.
            </p>
          </section>
        </div>

      </main>
    </div>
  );
}
