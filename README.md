# TextWise — All-in-One AI Writing, Plagiarism & Document Similarity Platform

> **Tagline:** *"Write Better. Compare Smarter. Communicate Clearly."*  
> **Course / Context:** Design and Analysis of Algorithms (DAA) Capstone Project  
> **Inspired by:** Modern professional writing interfaces (Grammarly-inspired layout, top nav + horizontal subnav, emerald green accents, white rounded panels, side-by-side editors).

---

## 🌟 Overview & Key Capabilities

**TextWise** is a full-stack, responsive web application engineered to solve writing refinement, text similarity analysis, and structural comparison challenges. Unlike superficial string counters, TextWise implements classical **Dynamic Programming (DP)** algorithms from first principles in Python, measuring runtimes with nanosecond precision and visualizing the underlying mathematical matrices.

### The Six Writing & Comparison Tools

1. **Similarity Check (`/similarity-check`) — Main DAA Core**:
   - Compares two documents (up to 1,000 words each) using exact Dynamic Programming.
   - Computes **Character-level LCS**, **Levenshtein Edit Distance**, **Word-Token LCS**, and **Jaccard Token Overlap**.
   - Formula validation:
     $$\text{LCS Similarity} = \frac{2 \times \text{LCS Length}}{\text{Length}(A) + \text{Length}(B)} \times 100$$
     $$\text{Edit Similarity} = \left(1 - \frac{\text{Edit Distance}}{\max(\text{Length}(A), \text{Length}(B))}\right) \times 100$$
     $$\text{Jaccard Similarity} = \frac{|A \cap B|}{|A \cup B|} \times 100$$
   - Generates interactive **2D DP Tables** with highlighted optimal traceback paths for short strings.
   - Measures actual execution time with Python's `time.perf_counter()`.
   - Generates Recharts metric distributions and downloadable JSON comparison reports.

2. **Plagiarism Checker (`/plagiarism-check`)**:
   - Document-to-document verbatim and paraphrased sequence comparison.
   - Highlights matching passages in pale green, inserted phrases in teal, and removed phrases in rose with strikethrough.
   - Clear ethical disclaimer distinguishing computational text similarity from proven academic dishonesty.

3. **Grammar Checker (`/grammar-check`)**:
   - Comprehensive rule-based and orthographic proofreading engine.
   - Categorizes issues into **Spelling**, **Grammar**, **Punctuation**, and **Style & Wordiness**.
   - Displays real-time corrections, explanation tooltips, individual "Apply" buttons, and a one-click "Accept All" feature.
   - Generates a clean corrected document preview, copyable to clipboard or downloadable as text.

4. **Paraphraser Tool (`/paraphraser`)**:
   - Rewrites text across 5 distinct tone modes: **Standard**, **Fluency**, **Formal**, **Simple**, and **Creative**.
   - Side-by-side comparison highlighting changed vocabulary while preserving factual data, proper names, and figures.
   - Integrates genuine external AI LLM services when configured, or provides local lexical substitution with clear status transparency.

5. **AI Writing Detector (`/ai-detector`)**:
   - Evaluates text predictability using genuine statistical distributions:
     - **Perplexity Index Proxy:** Lexical surprise and character/token entropy.
     - **Burstiness Metric:** Sentence length variance $\sigma / \mu$.
   - Highlights sentences according to estimated synthetic patterns vs. natural human rhythm.
   - Honest empirical disclaimer explaining the probabilistic uncertainty of statistical detectors.

6. **AI Humanizer (`/ai-humanizer`)**:
   - Polishes formulaic, robotic, or repetitive prose into organic human cadence.
   - Styles: **Natural Flow**, **Conversational**, **Crystal Clear**, and **Professional**.
   - Highlights changed phrases with live word counter and word limit enforcement.

---

## 🛠️ Technology Stack

| Layer | Technology | Details |
| :--- | :--- | :--- |
| **Frontend** | React 19 + Vite 8 | Fast build, modern React functional components |
| **Styling** | Tailwind CSS v3 | Custom emerald/forest green brand system (`#027E6F`), dark navy ink, glassmorphism |
| **Routing** | React Router v6 | Client-side routing, protected route guards, 404 handler |
| **Data Viz** | Recharts | Multi-metric similarity comparison & live Big-O benchmark curves |
| **Icons** | Lucide React | Consistent, accessible SVG iconography |
| **Backend** | Python 3.13 + FastAPI | Asynchronous REST API, automatic OpenAPI / Swagger documentation |
| **Database** | SQLite + SQLAlchemy | User accounts, comparison history, single-use password reset tokens |
| **Security** | Native bcrypt + python-jose | Salted password hashing, HMAC SHA-256 JWT tokens |
| **File Parsing** | `python-docx`, `pypdf` | Safe text extraction from `.txt`, `.docx`, and `.pdf` documents |
| **NLP & ML** | `language-tool-python`, `scikit-learn`, `nltk`, `pyspellchecker` | Hybrid context-aware grammar, TF-IDF cosine, WordNet semantics, spellcheck |
| **Testing** | pytest | 29 automated tests covering DAA algorithms, auth, API routes, and accuracy benchmarks |

---

## 📁 Project Architecture

```
c:\DAA CP\
├── backend/
│   ├── app/
│   │   ├── algorithms/             # Pure Python DAA algorithms (zero external dependencies)
│   │   │   ├── lcs.py              # Char & token LCS, DP table generator, traceback
│   │   │   ├── levenshtein.py      # Edit distance DP, edit operation tracking
│   │   │   ├── jaccard.py          # Word token & n-gram Jaccard set operations
│   │   │   ├── diff_reconstruction.py # SequenceMatcher segment diffs
│   │   │   └── similarity.py       # High-level coordinator, timing, formulas
│   │   ├── auth/
│   │   │   ├── security.py         # bcrypt hashing, JWT access token generation
│   │   │   └── dependencies.py     # get_current_user, get_optional_user
│   │   ├── routers/
│   │   │   ├── auth.py             # /api/auth (register, login, profile, reset)
│   │   │   ├── similarity.py       # /api/tools/similarity-check & benchmark
│   │   │   ├── plagiarism.py       # /api/tools/plagiarism-check
│   │   │   ├── grammar.py          # /api/tools/grammar-check
│   │   │   ├── paraphraser.py      # /api/tools/paraphraser
│   │   │   ├── ai_detector.py      # /api/tools/ai-detector
│   │   │   ├── ai_humanizer.py     # /api/tools/ai-humanizer
│   │   │   ├── file_upload.py      # /api/tools/extract-text (TXT, DOCX, PDF)
│   │   │   └── history.py          # /api/history (user-scoped CRUD)
│   │   ├── services/
│   │   │   ├── file_service.py     # Word count enforcement & file parser
│   │   │   ├── grammar_service.py  # Hybrid LanguageTool + NLP rules + PySpellChecker + LLM
│   │   │   ├── plagiarism_service.py # Hybrid DAA + TF-IDF + WordNet semantic overlap engine
│   │   │   └── ai_service.py       # 14-feature AI detector & context-aware humanizer
│   │   ├── config.py               # Pydantic BaseSettings, secrets, CORS
│   │   ├── database.py             # SQLite engine & SessionLocal
│   │   ├── models.py               # SQLAlchemy User, ComparisonRecord, PasswordResetToken
│   │   ├── schemas.py              # Pydantic v2 validation models
│   │   └── main.py                 # FastAPI application root & seed data
│   ├── tests/
│   │   ├── test_algorithms.py      # 9 algorithm correctness & edge-case tests
│   │   ├── test_auth_api.py        # 5 auth, password reset, and history isolation tests
│   │   ├── test_tools_api.py       # 10 writing tool, error-handling & word-limit tests
│   │   └── test_accuracy_evaluation.py # 5 benchmark evaluations (Precision/Recall/F1/FPR)
│   ├── requirements.txt
│   ├── .env.example
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── components/             # Navbar, ToolSubnav, WordCounter, FileUploadModal,
│   │   │                           # DPTableVisualizer, DiffViewer, Footer, ProtectedRoute
│   │   ├── context/                # AuthContext, ToastContext
│   │   ├── pages/                  # Home, SimilarityCheck, PlagiarismCheck, GrammarCheck,
│   │   │                           # Paraphraser, AIDetector, AIHumanizer, AlgorithmAnalysis,
│   │   │                           # History, Profile, About, HowItWorks, Privacy, Auth pages
│   │   ├── services/api.js         # Fetch client with auto JWT bearer injection
│   │   ├── App.jsx                 # Route definitions
│   │   ├── main.jsx
│   │   └── index.css               # Tailwind CSS directives
│   ├── package.json
│   ├── vite.config.js              # Proxy to http://127.0.0.1:8000
│   └── tailwind.config.js          # Brand green palette tokens
└── README.md
```

---

## 🚀 Setup & Execution Instructions

### Prerequisites
- Python 3.10+ (tested on Python 3.13)
- Node.js 18+ (tested on Node v24)
- npm 9+

---

### Step 1: Backend Setup & Launch

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Activate the virtual environment:
   - On Windows (PowerShell):
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   - On Linux / macOS:
     ```bash
     source venv/bin/activate
     ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Verify environment configuration:
   The backend comes with an active `.env` file configured for local development.
   ```ini
   SECRET_KEY=textwise_super_secret_jwt_key_2026_change_in_production
   DATABASE_URL=sqlite:///./textwise.db
   DEV_MODE=true
   MAX_WORD_LIMIT=1000
   ```
5. Run the automated test suite:
   ```bash
   python -m pytest tests -v
   ```
   *(All 29 tests should pass).*

6. Start the FastAPI backend server:
   ```bash
   python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   - API Docs: `http://127.0.0.1:8000/api/docs`
   - Health check: `http://127.0.0.1:8000/api/health`

---

### Step 2: Frontend Setup & Launch

1. Open a new terminal and navigate to `frontend`:
   ```bash
   cd frontend
   ```
2. Install dependencies (if not already installed):
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
4. Open your browser at:
   ```
   http://localhost:5173
   ```

---

## 🔑 Demo Account Credentials

A pre-seeded demonstration account is created automatically upon database initialization for rapid evaluation:

- **Email:** `demo@textwise.ai`
- **Password:** `Password123!`

Alternatively, you can click the **"Fill Demo Credentials"** button on the Login page (`/login`) or register a brand-new account on `/signup`.

---

## 🧪 Testing Summary

To run backend tests at any time from workspace root:
```powershell
backend\venv\Scripts\python.exe -m pytest backend/tests -v
```

Covered test suites:
- **`test_algorithms.py`**:
  - Identical strings (100% match)
  - Completely disjoint strings (0% LCS)
  - Classic Subsequence problem (e.g. `AGGTAB` vs `GXTXAYB` -> `GTAB`)
  - Token-level LCS
  - Levenshtein distance (e.g. `kitten` -> `sitting` = 3)
  - Jaccard token similarity & n-gram sets
  - Empty input handling & non-whitespace validation
  - Interactive DP table generation
  - Word diff reconstruction
- **`test_auth_api.py`**:
  - User registration & duplicate email rejection
  - Secure login & invalid credentials handling
  - Protected endpoints & JWT token validation
  - Forgot password & single-use reset token consumption
  - Strict user-isolated history privacy
- **`test_tools_api.py`**:
  - Similarity check endpoint with formula verification
  - 1,000-word limit validation & rejection of oversized inputs
  - Plagiarism comparison & overlap percentages
  - Grammar checker rule engine & categorizations
  - Paraphraser modes and diff highlights
  - AI Detector burstiness and perplexity heuristics
  - AI Humanizer styles
  - Live empirical benchmark generator

---

## 🔒 Privacy & Limitations Notice

1. **Zero Retention Policy:** By default, uploaded and submitted document contents are evaluated in-memory and discarded upon response generation.
2. **Document Ceiling:** A hard maximum of 1,000 words per document is enforced to maintain sub-second computational latency.
3. **External AI Configuration:** Optional external LLMs (OpenAI, Gemini) can be activated by setting `OPENAI_API_KEY` or `GEMINI_API_KEY` in `backend/.env`. When unconfigured, all tools operate transparently with local NLP, LanguageTool, TF-IDF/WordNet, and rule-based fallback engines.

---

## 📐 DAA & NLP Algorithm Reference

| Algorithm / Engine | Working Principle | Input | Output | Time Complexity | Space Complexity | Why & Where Used |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Character & Token LCS** | Bottom-up 2D Dynamic Programming matrix with optimal traceback | Two strings or token lists | LCS length, subsequence, DP table | $O(m \cdot n)$ | $O(m \cdot n)$ | Exact sequence alignment in Similarity Check, Plagiarism Checker, Algorithm Analysis |
| **Levenshtein Edit Distance** | DP cost matrix over insert, delete, and substitute operations | Two strings | Minimum edit distance, operation trace | $O(m \cdot n)$ | $O(m \cdot n)$ | Character-level edit distance in Similarity Check & Plagiarism Checker |
| **Jaccard & N-Gram Shingles** | Set intersection over union across tokens and $k$-shingles | Token / shingle sets | Overlap percentage & shared terms | $O(m + n)$ | $O(m + n)$ | Order-invariant overlap in Similarity Check & Plagiarism Checker |
| **SequenceMatcher Block Diff** | Longest contiguous matching blocks alignment | Token lists | Verbatim blocks & segment diffs | $O(n^2)$ worst / $O(n)$ avg | $O(n)$ | Highlighted diffs in Plagiarism Checker, Paraphraser, AI Humanizer |
| **TF-IDF Cosine + WordNet Alignment** | 1–2 gram TF-IDF vectors + symmetric WordNet Wu-Palmer / synonym alignment | Source & target documents/sentences | Cosine %, semantic %, linked sentence pairs | $O(S_A \cdot S_B \cdot L)$ | $O(V + S_A \cdot S_B)$ | Paraphrased & reordered sentence detection in Plagiarism Checker |
| **Hybrid Grammar Engine** | LanguageTool 6.8 + contextual NLP rules + PySpellChecker (+ optional LLM) | Text + tone | Non-overlapping `GrammarIssue`s with exact offsets | $O(N + R)$ | $O(N)$ | Context-aware proofreading in Grammar Checker |
| **14-Feature Linguistic Analyzer** | Shannon entropy, burstiness ($\sigma/\mu$), Guiraud TTR, $n$-gram repetition, opener & transition density | Text | Probabilistic score, uncertainty, sentence/paragraph diagnostics | $O(N)$ | $O(N)$ | Evidence-based AI pattern analysis in AI Writing Detector |
| **Context-Aware Style Rewriter** | Anchor protection + discourse de-robotization + style-specific transforms (+ optional LLM) | Text + style + seed | Rewritten text, diff, quality metrics | $O(N)$ | $O(N)$ | Natural, Conversational, Clear, Professional rewriting in AI Humanizer |
