# ⚡ Resume Screening Agent

An explainable, deterministic AI-assisted candidate evaluation and ranking system built with Python, Flask, SQLite, scikit-learn, and pandas. The system parses multi-format resumes (`.txt`, `.pdf`, `.docx`), extracts candidate qualifications, persists records in an integrated **SQLite database**, computes transparent relevance scores against a Job Description (JD), and provides both an interactive web application and a CLI interface.

---

## 📋 Table of Contents
- [Project Overview](#-project-overview)
- [System Architecture & File Structure](#-system-architecture--file-structure)
- [Installation Guide](#-installation-guide)
- [API Key Configuration](#-api-key-configuration)
- [How to Run the Agent End-to-End](#-how-to-run-the-agent-end-to-end)
- [Design Choices](#-design-choices)
- [Scoring Formula Breakdown](#-scoring-formula-breakdown)
- [Database Architecture](#-database-architecture)
- [Tradeoffs & Limitations](#-tradeoffs--limitations)
- [Fairness & Ethical AI Disclaimer](#-fairness--ethical-ai-disclaimer)

---

## 📌 Project Overview

Recruiting teams often receive hundreds of applicant resumes for a single opening. The **Resume Screening Agent** serves as a **recruiter decision-support system** that:
1. Ingests and parses candidate resumes across multiple formats (`.pdf`, `.docx`, `.txt`).
2. Extracts candidate names, technical skills, years of experience, and educational degrees.
3. Computes a deterministic 100-point composite relevance score against the target Job Description.
4. Generates human-readable explanations justifying every candidate's ranking.
5. Persists all resumes and evaluations into an integrated SQLite database (`resumes.db`).
6. Delivers results via a real-time web dashboard, interactive modal previews, and CSV/JSON exports.
7. Generates talent pool intelligence with **Skill Frequency Heatmaps**, **Score Distribution Curves**, **Experience Breakdowns**, and **Primary Skill Gap Detectors**.

---

## 📂 System Architecture & File Structure

```text
resume-screening-agent/
├── app.py                     # Main Flask web application & screening pipeline orchestrator
├── database.py                # SQLite database management layer (CRUD, schema, persistence)
├── resumes.db                 # SQLite database storing resumes, evaluations, and JDs
├── job_description.txt        # Active target Job Description (Junior Python Dev / Data Analyst)
├── resumes/                   # Folder containing candidate resume files (.txt, .pdf, .docx)
├── outputs/                   # Auto-generated reports folder
│   ├── ranked_candidates.csv  # Ranked spreadsheet with sub-scores & reasoning
│   └── ranked_candidates.json # Structured JSON data with complete score breakdowns
├── templates/
│   └── index.html             # Web application UI dashboard template
├── static/
│   ├── css/
│   │   └── style.css          # Vanilla CSS design system stylesheet
│   └── js/
│       └── main.js            # Frontend JavaScript for filtering, sorting, modals, uploads
├── sample_data_generator.py   # Test suite generating 12 multi-format fictional resumes
├── requirements.txt           # Python dependencies
├── README.md                  # Complete project documentation & user guide
├── SCORING_METHOD.md          # Deep-dive mathematical scoring documentation
└── .gitignore                 # Standard Python ignore rules
```

---

## 🛠️ Installation Guide

Follow these steps to set up and run the project from scratch on any machine (Windows, macOS, or Linux).

### 1. Prerequisites
- **Python 3.9, 3.10, 3.11, or 3.12** installed on your system.
- `pip` (Python package manager).

Verify Python installation:
```bash
python --version
```

### 2. Clone or Navigate to the Project Directory
```bash
cd "path/to/Resume Screening Agent"
```

### 3. Create a Virtual Environment (Recommended)

**On Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**On Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
Install all required libraries using `requirements.txt`:
```bash
pip install -r requirements.txt
```

#### Included Libraries:
- **`flask`**: Serves the web interface and REST API endpoints.
- **`pandas`**: Structured data processing and CSV generation.
- **`scikit-learn`**: TF-IDF vectorization and Cosine Similarity computations.
- **`PyPDF2`**: Binary text extraction from PDF resumes.
- **`python-docx`**: Paragraph and table extraction from DOCX resumes.

---

## 🔑 API Key Configuration

> [!NOTE]
> **NO API KEYS OR PAID SERVICES REQUIRED.**
> 
> This project is intentionally designed with **100% deterministic, local Python algorithms** (TF-IDF vectorization, cosine similarity, rule-based extraction, and SQLite). 
> - You do **NOT** need an OpenAI API key, Anthropic API key, or cloud subscription.
> - The entire application runs offline, with zero external network dependencies, zero API costs, and complete candidate data privacy.

---

## 🚀 How to Run the Agent End-to-End

### Step 1: Generate Sample Resumes (Optional)
To create 12 fictional test resumes covering strong, moderate, and weak matches across `.txt`, `.docx`, and `.pdf` formats:
```bash
python sample_data_generator.py
```

### Step 2: Start the Application (Web Dashboard Mode)
Run the main script:
```bash
python app.py
```
What happens automatically:
1. Parses `job_description.txt` and all resumes in `resumes/`.
2. Computes the 100-point scores and ranks all candidates.
3. Saves the results to `outputs/ranked_candidates.csv` and `outputs/ranked_candidates.json`.
4. Saves all resumes and evaluations into the `resumes.db` SQLite database.
5. Starts the local web server and **automatically opens your web browser** at:  
   👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)** *(or `http://localhost:5000`)*

---

### Step 3: Use the Web Dashboard

Inside the browser interface, you can:
- 📊 **View Ranked Candidates**: Browse candidates in either **Table View** (with visual progress meters) or **Cards Grid View**.
- 🔍 **Live Search & Filter**: Search candidates by name, skill keyword, or file name; filter by *Strong Match (≥70%)*, *Moderate Match (45-69%)*, or *Weak Match (<45%)*.
- 🔎 **Candidate Details Modal**: Click any candidate row to open a full breakdown:
  - 4-quadrant score breakdown (Final Score, Skills Match, NLP Similarity, Work Experience).
  - Recruiter reasoning narrative explaining why the candidate received their score.
  - Matched required skills (Green badges) vs missing required skills (Red badges).
  - Extracted education and credentials.
- ➕ **Add Real Resumes**:
  - **Upload Files**: Click **"➕ Add Resumes"** to drag & drop `.pdf`, `.docx`, or `.txt` files.
  - **Paste Text**: Paste plain resume text directly to evaluate a candidate without creating a file first.
- ✏️ **Edit Job Description**: Click **"Edit JD"** in the sidebar to modify role requirements and re-score all candidates with 1 click.
- 📁 **Manage Resumes**: Delete specific resumes, clear all dummy resumes, or restore the 12 sample candidates.
- 📥 **Export Results**: Download `ranked_candidates.csv` or `ranked_candidates.json` directly from the top navigation bar.

---

### 💻 Step 4: Run in Terminal / CLI Only Mode

If you prefer to run the screening engine in headless / terminal-only mode without opening a web server:
```bash
python app.py --cli
```

#### Terminal Output Preview:
```text
==========================================================================================
RANK  | CANDIDATE NAME       | SCORE   | SKILLS (50%) | NLP (30%)  | EXP      | MATCHED SKILLS
------------------------------------------------------------------------------------------
#1    | Alex Morgan          |  75.7% |      100.0% |     19.1% | 3.0 years | Data Visualization, Git, ...
#2    | Rachel Green         |  75.2% |      100.0% |     17.2% | 3.0 years | Data Visualization, Git, ...
#3    | Priya Sharma         |  74.6% |      100.0% |     15.2% | 2.5 years | Data Visualization, Git, ...
#4    | Marcus Vance         |  74.2% |      100.0% |     14.1% | 4.0 years | Data Visualization, Git, ...
#5    | David Kim            |  55.8% |       66.7% |      8.1% | 2.0 years | Data Visualization, Git, ...
#6    | Elena Rostova        |  52.3% |       66.7% |      9.1% | 1.5 years | Git, Pandas, Python, SQL
#7    | Sarah Jenkins        |  47.5% |       50.0% |      8.4% | 2.0 years | Git, Python, REST APIs
#8    | Liam O'Connor        |  44.9% |       66.7% |      9.3% | 0.5 years | Git, Pandas, Python, SQL
#9    | Jordan Lee           |  39.5% |       50.0% |      6.6% | 1.0 years | Pandas, Python, SQL
#10   | Carlos Mendez        |  29.4% |       16.7% |      3.6% | 3.0 years | Git
#11   | Emily Watson         |  20.6% |        0.0% |      1.9% | 4.0 years | None
#12   | Michael Chang        |  20.4% |        0.0% |      1.2% | 5.0 years | None
==========================================================================================
```

---

## 🎨 Design Choices

1. **Deterministic NLP vs. Non-Deterministic LLMs**:
   - *Choice*: Used `scikit-learn` TF-IDF vectorization with unigram/bigram tokens and cosine similarity over generative LLMs (e.g. GPT-4).
   - *Rationale*: Guarantees 100% deterministic reproducibility, zero latency, zero API costs, full transparency, and zero risk of hallucinating candidate qualifications.
2. **Multi-Format Extraction Pipeline**:
   - *Choice*: Custom extractors for `.txt`, `.pdf` (`PyPDF2`), and `.docx` (`python-docx`) with boundary-safe regex pattern matching.
   - *Rationale*: Allows recruiters to drop real resumes directly into the system without manual pre-conversion.
3. **SQLite Persistence Layer**:
   - *Choice*: Lightweight, zero-config local relational database (`database.py` with `resumes`, `evaluations`, and `job_descriptions` tables).
   - *Rationale*: Eliminates complex external database server setups (Postgres/MySQL) while providing structured CRUD operations and persistence across runs.
4. **Dual Interface (Web Dashboard + CLI)**:
   - *Choice*: Built an interactive Flask web UI using Vanilla CSS and JavaScript, accompanied by a `--cli` flag.
   - *Rationale*: Provides human recruiters with an intuitive visual experience while retaining scriptability for automated workflows.

---

## ⚖️ Scoring Formula Breakdown

The candidate relevance score is calculated on a **0 to 100 percentage scale**:

$$\text{Final Score} = (0.50 \times \text{Skills}) + (0.30 \times \text{NLP}) + (0.15 \times \text{Experience}) + (0.05 \times \text{Education})$$

| Component | Weight | Calculation Method | Description |
| :--- | :---: | :--- | :--- |
| **1. Required Skills Match** | **50%** | $\frac{|\mathcal{S}_{\text{cand}} \cap \mathcal{S}_{\text{req}}|}{|\mathcal{S}_{\text{req}}|} \times 100$ | Set intersection of required vs extracted skills. |
| **2. NLP Context Similarity** | **30%** | $\text{Cosine Similarity}(\vec{u}_{\text{JD}}, \vec{v}_{\text{Resume}}) \times 100$ | TF-IDF unigram+bigram semantic vocabulary alignment. |
| **3. Relevant Work Experience** | **15%** | $\min(1.0, \frac{\text{Exp}_{\text{cand}}}{\text{Exp}_{\text{req}}}) \times 100$ | Linear scaling of career tenure relative to JD target. |
| **4. Education & Credentials** | **5%** | Categorical Degree Verification | 100% for Bachelor/Master/PhD; 75% for Diploma/Cert. |

For detailed mathematical derivations and worked examples, see [SCORING_METHOD.md](file:///c:/Users/jeeva/OneDrive/Desktop/Resume%20Screening%20Agent/SCORING_METHOD.md).

---

## 🗄️ Database Architecture

The SQLite database (`resumes.db`) automatically persists data across 3 relational tables:

```
┌────────────────────────────────────────────────────────┐
│                        RESUMES                         │
├────────────────────────────────────────────────────────┤
│ id (PK)              INTEGER                           │
│ filename             TEXT (UNIQUE)                     │
│ candidate_name       TEXT                              │
│ skills               TEXT (JSON array)                 │
│ experience_years     REAL                              │
│ education            TEXT                              │
│ raw_text             TEXT                              │
│ file_format          TEXT (PDF/DOCX/TXT)               │
│ file_size_kb         REAL                              │
│ created_at           TIMESTAMP                         │
└────────────────────────────────────────────────────────┘
                           │
                           │ 1-to-many
                           ▼
┌────────────────────────────────────────────────────────┐
│                      EVALUATIONS                       │
├────────────────────────────────────────────────────────┤
│ id (PK)              INTEGER                           │
│ resume_id (FK)       INTEGER                           │
│ candidate_name       TEXT                              │
│ final_score          REAL                              │
│ skills_score         REAL                              │
│ nlp_score            REAL                              │
│ experience_score     REAL                              │
│ education_score      REAL                              │
│ matched_skills       TEXT                              │
│ missing_skills       TEXT                              │
│ rank                 INTEGER                           │
│ explanation          TEXT                              │
│ evaluated_at         TIMESTAMP                         │
└────────────────────────────────────────────────────────┘
```

---

## ⚠️ Tradeoffs & Limitations

1. **Keyword Synonyms vs. Semantic Embeddings**:
   - *Limitation*: The skill extractor uses boundary-aware regex matching against a canonical taxonomy map. If a candidate uses an unusual synonym not present in the map, it may not be recognized as a hard skill match.
   - *Mitigation*: The 30% TF-IDF NLP similarity component captures broader contextual vocabulary even if an exact skill keyword is phrased differently.
2. **Complex Multi-Column PDF Formatting**:
   - *Limitation*: Standard PDF text extractors (`PyPDF2`) extract text stream order. Complex multi-column graphic resumes may concatenate text across columns.
   - *Mitigation*: Text pre-processing handles newline tokenization and regex boundary lookarounds to maintain keyword detection accuracy.
3. **Chronological Timeline Parsing**:
   - *Limitation*: Career breaks, concurrent internships, or freelance side-projects may be simplified into total tenure estimates.
   - *Mitigation*: The extractor prioritizes explicit summary statements (e.g. *"3 years of experience"*) and isolates the Experience section from academic graduation dates.

---

## 🛡️ Fairness & Ethical AI Disclaimer

> [!IMPORTANT]
> **Recruiter Decision-Support Tool — Not an Automated Decision-Maker**:
> - **Anti-Bias Guarantee**: The scoring algorithm strictly excludes and ignores all protected and personal demographic attributes, including **age, gender, race, ethnicity, religion, caste, nationality, disability, marital status, and photographs**.
> - **Human Oversight**: This tool is designed to assist human recruiters in organizing large candidate volumes. Final hiring decisions must always involve comprehensive human review.
