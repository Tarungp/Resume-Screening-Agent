"""
=============================================================================
                       RESUME SCREENING AGENT
=============================================================================
An explainable, deterministic AI candidate screening system that
ranks a batch of resumes against a Job Description (JD) using NLP and
structured feature extraction, complete with an interactive Web Application.

Core Principles:
1. Recruiter Decision Support: Provides recommendations and transparent scores.
2. Fairness Guarantee: Strictly ignores protected attributes (age, gender,
   religion, caste, race, photo, marital status).
3. Deterministic & Local: No paid external APIs required.
4. Multi-Format: Supports .txt, .pdf, and .docx resumes.

Scoring Breakdown (100% Total):
- 50%: Required Skills Match
- 30%: NLP Similarity (TF-IDF + Cosine Similarity)
- 15%: Relevant Experience Match
-  5%: Education / Certification Match
=============================================================================
"""

import os
import re
import sys
import json
import glob
import webbrowser
import threading
from typing import Dict, List, Any, Tuple, Optional

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from flask import Flask, render_template, request, jsonify, send_file

# Database layer
import database

# Document parsers
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    import docx
except ImportError:
    docx = None

# Initialize Flask application & SQLite Database
app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload limit
database.init_db()

# Global in-memory cache of latest screening results
LATEST_RESULTS: Dict[str, Any] = {
    "candidates": [],
    "jd": None
}


# =============================================================================
# 1. FILE PARSING & TEXT EXTRACTION
# =============================================================================

def extract_text_from_txt(file_path: str) -> str:
    """Reads and extracts plain text from a .txt file."""
    for encoding in ["utf-8", "latin-1", "cp1252"]:
        try:
            with open(file_path, "r", encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def extract_text_from_pdf(file_path: str) -> str:
    """Extracts text content from a .pdf file using PyPDF2."""
    if PyPDF2 is None:
        raise ImportError("PyPDF2 is not installed. Run: pip install PyPDF2")

    extracted_pages = []
    with open(file_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page_idx, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    extracted_pages.append(page_text)
            except Exception as e:
                print(f"  [!] Warning: Failed extracting page {page_idx + 1} from {os.path.basename(file_path)}: {e}")

    return "\n".join(extracted_pages)


def extract_text_from_docx(file_path: str) -> str:
    """Extracts text from paragraphs and tables in a .docx file."""
    if docx is None:
        raise ImportError("python-docx is not installed. Run: pip install python-docx")

    doc = docx.Document(file_path)
    text_chunks = []

    # Extract standard paragraphs
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            text_chunks.append(paragraph.text.strip())

    # Extract text from any tables in the resume
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    text_chunks.append(cell.text.strip())

    return "\n".join(text_chunks)


def extract_text_from_file(file_path: str) -> Tuple[str, Optional[str]]:
    """
    Dispatcher function to extract text from supported file types (.txt, .pdf, .docx).
    Returns (extracted_text, error_message).
    """
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == ".txt":
            return extract_text_from_txt(file_path), None
        elif ext == ".pdf":
            return extract_text_from_pdf(file_path), None
        elif ext == ".docx":
            return extract_text_from_docx(file_path), None
        else:
            return "", f"Unsupported file extension: {ext}"
    except Exception as e:
        return "", f"Error reading file: {str(e)}"


# =============================================================================
# 2. FEATURE EXTRACTION (NAME, SKILLS, EXPERIENCE, EDUCATION)
# =============================================================================

# Comprehensive taxonomy of skills for normalized boundary matching
CANONICAL_SKILLS_MAP = {
    # Programming Languages
    "python": "Python",
    "sql": "SQL",
    "r": "R",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "c++": "C++",
    "c#": "C#",
    "java": "Java",
    "bash": "Bash",
    
    # Data & Analytics Libraries
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scipy": "Scipy",
    "scikit-learn": "Scikit-Learn",
    "sklearn": "Scikit-Learn",
    "matplotlib": "Matplotlib",
    "seaborn": "Seaborn",
    
    # Data Visualization & BI Tools
    "data visualization": "Data Visualization",
    "data viz": "Data Visualization",
    "tableau": "Tableau",
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "excel": "Excel",
    
    # Web, Backend, & APIs
    "rest api": "REST APIs",
    "rest apis": "REST APIs",
    "restful api": "REST APIs",
    "restful apis": "REST APIs",
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "react": "React",
    "redux": "Redux",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    
    # Databases & DevOps
    "git": "Git",
    "github": "Git",
    "gitlab": "Git",
    "docker": "Docker",
    "aws": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "snowflake": "Snowflake",
    "redis": "Redis",
    "linux": "Linux",
    
    # Design & Marketing
    "adobe photoshop": "Photoshop",
    "photoshop": "Photoshop",
    "adobe illustrator": "Illustrator",
    "illustrator": "Illustrator",
    "figma": "Figma",
    "ui/ux": "UI/UX",
    "ui/ux design": "UI/UX",
    "seo": "SEO",
    "sem": "SEM",
    "google ads": "Google Ads",
    "google analytics": "Google Analytics",
}


def extract_candidate_name(text: str, filename: str) -> str:
    """
    Extracts the candidate's name from the first few lines of the resume,
    falling back to formatted filename if not found.
    """
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    
    ignored_keywords = [
        "resume", "curriculum", "vitae", "cv", "page", "contact", "summary",
        "profile", "email", "phone", "http", "www", "github", "linkedin",
        "experience", "education", "skills"
    ]
    
    for line in lines[:5]:
        words = line.split()
        if 1 <= len(words) <= 4:
            lower_line = line.lower()
            if not any(k in lower_line for k in ignored_keywords) and not any(char.isdigit() for char in line):
                if len(line) <= 40 and "@" not in line and ":" not in line and "|" not in line:
                    return line.strip()

    base = os.path.splitext(filename)[0]
    base = re.sub(r"^(resume|cv)[_\-\s]*", "", base, flags=re.IGNORECASE)
    parts = re.split(r"[_\-\s]+", base)
    cleaned_name = " ".join([p.capitalize() for p in parts if p])
    return cleaned_name if cleaned_name else "Anonymous Candidate"


def extract_skills(text: str) -> List[str]:
    """
    Extracts recognized technical and professional skills using boundary-safe regex matching.
    """
    detected_skills = set()
    sorted_keywords = sorted(CANONICAL_SKILLS_MAP.keys(), key=lambda x: len(x), reverse=True)
    
    for keyword in sorted_keywords:
        pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"
        if re.search(pattern, text, re.IGNORECASE):
            detected_skills.add(CANONICAL_SKILLS_MAP[keyword])
            
    return sorted(list(detected_skills))


def extract_years_of_experience(text: str) -> float:
    """
    Extracts total years of experience from explicit statements or date ranges.
    Prioritizes the Work Experience section and ignores Education date ranges.
    Returns estimated years as a float.
    """
    pattern_explicit = r"(\d+(?:\.\d+)?)\s*(?:\+|-)?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+experience|\s+industry experience|\s+exp|\s+in|\s+hands-on|\s+working)?"
    
    # 1. Check summary / top section
    for line in text.split("\n")[:15]:
        m = re.search(pattern_explicit, line, re.IGNORECASE)
        if m:
            try:
                val = float(m.group(1))
                if 0.2 <= val <= 35:
                    return round(val, 1)
            except ValueError:
                pass

    # 2. Isolate Experience section
    exp_text = text
    lower_text = text.lower()
    exp_start = -1
    for heading in ["professional experience:", "work experience:", "experience:", "employment history:"]:
        pos = lower_text.find(heading)
        if pos != -1:
            exp_start = pos
            break

    if exp_start != -1:
        edu_start = -1
        for edu_heading in ["education", "academic", "qualifications", "certifications"]:
            epos = lower_text.find(edu_heading, exp_start + 15)
            if epos != -1:
                if edu_start == -1 or epos < edu_start:
                    edu_start = epos
        if edu_start != -1:
            exp_text = text[exp_start:edu_start]
        else:
            exp_text = text[exp_start:]

    matches = re.finditer(pattern_explicit, exp_text, re.IGNORECASE)
    years_found = []
    for m in matches:
        try:
            val = float(m.group(1))
            if 0.2 <= val <= 35:
                years_found.append(val)
        except ValueError:
            pass

    if years_found:
        return round(max(years_found), 1)

    # 3. Calculate from date ranges in experience section
    pattern_dates = r"\b(20[0-2]\d|199\d)\s*(?:-|–|to)\s*(20[0-2]\d|present|current)\b"
    date_matches = list(re.finditer(pattern_dates, exp_text, re.IGNORECASE))
    current_year = 2024
    calculated_years = 0.0
    for dm in date_matches:
        start_yr = int(dm.group(1))
        end_str = dm.group(2).lower()
        end_yr = current_year if ("present" in end_str or "current" in end_str) else int(end_str)
        diff = end_yr - start_yr
        if 0 < diff <= 35:
            calculated_years += float(diff)

    if calculated_years > 0:
        return round(min(calculated_years, 30.0), 1)

    # Fallback to general explicit search
    all_explicit = re.finditer(pattern_explicit, text, re.IGNORECASE)
    for m in all_explicit:
        try:
            val = float(m.group(1))
            if 0.2 <= val <= 35:
                return round(val, 1)
        except ValueError:
            pass

    return 0.0


def extract_education(text: str) -> str:
    """
    Extracts the highest level of education or primary degree mentioned.
    """
    lower_text = text.lower()
    
    if re.search(r"\b(ph\.?d|doctorate|doctor of philosophy)\b", lower_text):
        return "Ph.D. / Doctorate"
    elif re.search(r"\b(master(?:'s)?|m\.?s\.?|m\.?sc\.?|m\.?tech|mba|mca)\b", lower_text):
        return "Master's Degree (M.S. / M.Tech / MBA / MCA)"
    elif re.search(r"\b(bachelor(?:'s)?|b\.?s\.?|b\.?sc\.?|b\.?tech|b\.?e\.?|b\.?b\.?a\.?|b\.?a\.?|undergraduate)\b", lower_text):
        return "Bachelor's Degree (B.S. / B.Tech / B.E. / B.A.)"
    elif re.search(r"\b(diploma|associate(?:'s)? degree)\b", lower_text):
        return "Associate Degree / Diploma"
    elif re.search(r"\b(bootcamp|certificate|certified)\b", lower_text):
        return "Professional Certificate / Bootcamp"
    
    return "Not Specified / Other"


# =============================================================================
# 3. JOB DESCRIPTION PARSING
# =============================================================================

def parse_job_description(jd_text: str) -> Dict[str, Any]:
    """
    Parses the Job Description to extract required skills, minimum experience,
    and required education level.
    """
    req_skills = []
    skills_section_match = re.search(r"Required Skills:(.*?)(?:Preferred|Bonus|Qualifications|Education|\Z)", jd_text, re.DOTALL | re.IGNORECASE)
    
    if skills_section_match:
        section_text = skills_section_match.group(1)
        req_skills = extract_skills(section_text)
    
    if not req_skills:
        req_skills = extract_skills(jd_text)

    req_exp = extract_years_of_experience(jd_text)
    if req_exp == 0.0:
        req_exp = 2.0

    req_edu = extract_education(jd_text)

    return {
        "text": jd_text,
        "required_skills": req_skills,
        "min_experience_years": req_exp,
        "required_education": req_edu
    }


# =============================================================================
# 4. NLP SIMILARITY ENGINE (TF-IDF + COSINE SIMILARITY)
# =============================================================================

def compute_nlp_similarities(jd_text: str, resumes_texts: List[str]) -> List[float]:
    """
    Computes TF-IDF vector representations and Cosine Similarity scores
    between the Job Description and each Resume.
    """
    if not resumes_texts:
        return []

    corpus = [jd_text] + resumes_texts
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=5000,
        sublinear_tf=True
    )
    
    try:
        tfidf_matrix = vectorizer.fit_transform(corpus)
        jd_vector = tfidf_matrix[0:1]
        resume_vectors = tfidf_matrix[1:]
        similarities = cosine_similarity(jd_vector, resume_vectors)[0]
        return [float(sim) for sim in similarities]
    except Exception as e:
        print(f"  [!] Error computing TF-IDF: {e}. Defaulting similarity to 0.0.")
        return [0.0] * len(resumes_texts)


# =============================================================================
# 5. SCORING & EXPLAINABLE REASONING ENGINE
# =============================================================================

def score_candidate(
    candidate_info: Dict[str, Any],
    jd_info: Dict[str, Any],
    nlp_similarity: float
) -> Dict[str, Any]:
    """
    Calculates the 100-point weighted explainable score according to:
    - 50%: Required Skills Match
    - 30%: NLP Similarity (TF-IDF)
    - 15%: Relevant Work Experience
    -  5%: Education / Certification Match
    """
    # 1. Skills Match (50%)
    cand_skills = set(candidate_info["skills"])
    req_skills = set(jd_info["required_skills"])
    
    matched_skills = sorted(list(cand_skills.intersection(req_skills)))
    missing_skills = sorted(list(req_skills.difference(cand_skills)))
    
    if req_skills:
        skills_score = (len(matched_skills) / len(req_skills)) * 100.0
    else:
        skills_score = 100.0
    skills_score = min(100.0, max(0.0, skills_score))

    # 2. NLP Similarity Score (30%)
    nlp_score = min(100.0, max(0.0, nlp_similarity * 100.0))

    # 3. Work Experience Score (15%)
    cand_exp = candidate_info["experience_years"]
    min_exp = jd_info["min_experience_years"]
    
    if min_exp > 0:
        exp_score = min(100.0, (cand_exp / min_exp) * 100.0)
    else:
        exp_score = 100.0
    exp_score = min(100.0, max(0.0, exp_score))

    # 4. Education Score (5%)
    cand_edu = candidate_info["education"]
    if "Doctorate" in cand_edu or "Master" in cand_edu or "Bachelor" in cand_edu:
        edu_score = 100.0
    elif "Associate" in cand_edu or "Certificate" in cand_edu:
        edu_score = 75.0
    else:
        edu_score = 40.0

    # Final Weighted Composite Score
    final_score = (
        (0.50 * skills_score) +
        (0.30 * nlp_score) +
        (0.15 * exp_score) +
        (0.05 * edu_score)
    )
    final_score = round(final_score, 2)

    # 5. Generate Clear Explainable Reasoning
    reasoning_parts = []
    
    if len(matched_skills) == len(req_skills):
        reasoning_parts.append(f"Full skills match ({len(matched_skills)}/{len(req_skills)}: {', '.join(matched_skills)}).")
    elif matched_skills:
        reasoning_parts.append(f"Matched {len(matched_skills)}/{len(req_skills)} required skills ({', '.join(matched_skills)}); Missing: {', '.join(missing_skills)}.")
    else:
        reasoning_parts.append(f"No required skills matched. Missing all: {', '.join(missing_skills)}.")

    if cand_exp >= min_exp:
        reasoning_parts.append(f"Meets experience requirement with {cand_exp:.1f} yrs (req: {min_exp:.1f} yrs).")
    elif cand_exp > 0:
        reasoning_parts.append(f"Has {cand_exp:.1f} yrs experience (below {min_exp:.1f} yrs target).")
    else:
        reasoning_parts.append(f"No verifiable years of experience extracted.")

    reasoning_parts.append(f"Education: {cand_edu}.")

    if nlp_score >= 14.0:
        reasoning_parts.append(f"High contextual text similarity ({nlp_score:.1f}%).")
    elif nlp_score >= 7.0:
        reasoning_parts.append(f"Moderate contextual text similarity ({nlp_score:.1f}%).")
    else:
        reasoning_parts.append(f"Low contextual relevance to Job Description ({nlp_score:.1f}%).")

    explanation = " ".join(reasoning_parts)

    return {
        "candidate_name": candidate_info["name"],
        "filename": candidate_info["filename"],
        "final_score": final_score,
        "sub_scores": {
            "skills_score_50pct": round(skills_score, 2),
            "nlp_similarity_30pct": round(nlp_score, 2),
            "experience_score_15pct": round(exp_score, 2),
            "education_score_5pct": round(edu_score, 2)
        },
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "extracted_skills": candidate_info["skills"],
        "extracted_experience": f"{cand_exp:.1f} years",
        "extracted_education": cand_edu,
        "explanation": explanation
    }


# =============================================================================
# 6. PIPELINE ORCHESTRATION & FILE EXPORT
# =============================================================================

def run_screening_pipeline(
    jd_path: str = "job_description.txt",
    resumes_dir: str = "resumes",
    output_dir: str = "outputs"
) -> Dict[str, Any]:
    """
    Executes the entire resume screening pipeline and exports CSV/JSON.
    Returns dictionary with parsed JD and scored candidates list.
    """
    global LATEST_RESULTS

    if not os.path.exists(jd_path):
        return {"error": f"Job description file not found at '{jd_path}'."}

    with open(jd_path, "r", encoding="utf-8", errors="replace") as f:
        jd_raw_text = f.read()

    jd_info = parse_job_description(jd_raw_text)

    if not os.path.exists(resumes_dir):
        os.makedirs(resumes_dir, exist_ok=True)

    resume_patterns = [
        os.path.join(resumes_dir, "*.txt"),
        os.path.join(resumes_dir, "*.pdf"),
        os.path.join(resumes_dir, "*.docx")
    ]
    resume_files = []
    for pattern in resume_patterns:
        resume_files.extend(glob.glob(pattern))

    parsed_candidates = []
    valid_resumes_texts = []

    for file_path in resume_files:
        fname = os.path.basename(file_path)
        text, error = extract_text_from_file(file_path)

        if error or not text.strip():
            continue

        name = extract_candidate_name(text, fname)
        skills = extract_skills(text)
        exp_years = extract_years_of_experience(text)
        edu = extract_education(text)

        candidate_dict = {
            "name": name,
            "filename": fname,
            "file_path": file_path,
            "text": text,
            "skills": skills,
            "experience_years": exp_years,
            "education": edu
        }
        parsed_candidates.append(candidate_dict)
        valid_resumes_texts.append(text)
        
        # Save or update candidate record in SQLite database
        database.save_resume_to_db(candidate_dict)

    if not parsed_candidates:
        LATEST_RESULTS = {"candidates": [], "jd": jd_info}
        return LATEST_RESULTS

    # Save active job description to database
    database.save_job_description_to_db(jd_info)

    nlp_similarities = compute_nlp_similarities(jd_info["text"], valid_resumes_texts)

    scored_candidates = []
    for cand, nlp_sim in zip(parsed_candidates, nlp_similarities):
        result = score_candidate(cand, jd_info, nlp_sim)
        scored_candidates.append(result)

    scored_candidates.sort(key=lambda x: x["final_score"], reverse=True)

    for idx, candidate in enumerate(scored_candidates, 1):
        candidate["rank"] = idx

    # Save evaluations batch to SQLite database
    database.save_evaluations_to_db(scored_candidates)

    # Export to CSV & JSON
    os.makedirs(output_dir, exist_ok=True)
    csv_path = os.path.join(output_dir, "ranked_candidates.csv")
    json_path = os.path.join(output_dir, "ranked_candidates.json")

    csv_rows = []
    for c in scored_candidates:
        csv_rows.append({
            "Rank": c["rank"],
            "Candidate Name": c["candidate_name"],
            "Final Score (%)": c["final_score"],
            "Skills Match Score (50%)": c["sub_scores"]["skills_score_50pct"],
            "NLP Similarity Score (30%)": c["sub_scores"]["nlp_similarity_30pct"],
            "Experience Score (15%)": c["sub_scores"]["experience_score_15pct"],
            "Education Score (5%)": c["sub_scores"]["education_score_5pct"],
            "Matched Skills": ", ".join(c["matched_skills"]),
            "Missing Skills": ", ".join(c["missing_skills"]),
            "Extracted Experience": c["extracted_experience"],
            "Extracted Education": c["extracted_education"],
            "Reasoning & Explanation": c["explanation"],
            "Resume Filename": c["filename"]
        })

    df = pd.DataFrame(csv_rows)
    df.to_csv(csv_path, index=False, encoding="utf-8")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(scored_candidates, f, indent=2, ensure_ascii=False)

    LATEST_RESULTS = {
        "candidates": scored_candidates,
        "jd": jd_info
    }
    return LATEST_RESULTS


# =============================================================================
# 7. FLASK WEB SERVER & API ROUTES
# =============================================================================

@app.route("/")
def index():
    """Renders the main screening dashboard web application."""
    return render_template("index.html")


@app.route("/api/results", methods=["GET"])
def get_results():
    """Returns the latest screening results."""
    global LATEST_RESULTS
    if not LATEST_RESULTS["candidates"]:
        run_screening_pipeline()
    return jsonify({
        "status": "success",
        "candidates": LATEST_RESULTS["candidates"],
        "jd": LATEST_RESULTS["jd"]
    })


@app.route("/api/screen", methods=["POST"])
def trigger_screening():
    """Re-runs the screening analysis against all resumes."""
    res = run_screening_pipeline()
    return jsonify({
        "status": "success",
        "candidates": res.get("candidates", []),
        "jd": res.get("jd", None)
    })


@app.route("/api/jd", methods=["GET", "POST"])
def handle_jd():
    """Gets or updates the active Job Description."""
    jd_path = "job_description.txt"
    if request.method == "POST":
        data = request.get_json() or {}
        new_text = data.get("text", "").strip()
        if not new_text:
            return jsonify({"status": "error", "message": "JD text cannot be empty."}), 400
        with open(jd_path, "w", encoding="utf-8") as f:
            f.write(new_text)
        res = run_screening_pipeline()
        return jsonify({
            "status": "success",
            "message": "Job Description updated and resumes re-ranked.",
            "candidates": res.get("candidates", []),
            "jd": res.get("jd", None)
        })

    # GET request
    if os.path.exists(jd_path):
        with open(jd_path, "r", encoding="utf-8", errors="replace") as f:
            jd_text = f.read()
        return jsonify({
            "status": "success",
            "data": parse_job_description(jd_text)
        })
    return jsonify({"status": "error", "message": "Job description file not found."}), 404


@app.route("/api/upload", methods=["POST"])
def upload_resumes():
    """Handles uploading new resume files (.txt, .pdf, .docx)."""
    if "files" not in request.files:
        return jsonify({"status": "error", "message": "No files attached."}), 400

    uploaded_files = request.files.getlist("files")
    saved_count = 0
    os.makedirs("resumes", exist_ok=True)

    for file in uploaded_files:
        if file.filename:
            ext = os.path.splitext(file.filename)[1].lower()
            if ext in [".txt", ".pdf", ".docx"]:
                # Sanitize filename
                safe_name = os.path.basename(file.filename)
                dest = os.path.join("resumes", safe_name)
                file.save(dest)
                saved_count += 1

    res = run_screening_pipeline()
    return jsonify({
        "status": "success",
        "message": f"Successfully added {saved_count} resume file(s).",
        "candidates": res.get("candidates", [])
    })


@app.route("/api/resume/text", methods=["POST"])
def add_resume_text():
    """Adds a new candidate resume directly from pasted plain text."""
    data = request.get_json() or {}
    cand_name = data.get("name", "").strip()
    cand_content = data.get("content", "").strip()

    if not cand_content:
        return jsonify({"status": "error", "message": "Resume text cannot be empty."}), 400

    # Auto-generate filename based on candidate name or fallback
    if cand_name:
        clean_slug = re.sub(r"[^a-zA-Z0-9]+", "_", cand_name.lower()).strip("_")
        filename = f"resume_{clean_slug}.txt"
    else:
        # Extract first line or generic name
        first_line = cand_content.split("\n")[0].strip()
        clean_slug = re.sub(r"[^a-zA-Z0-9]+", "_", first_line[:30].lower()).strip("_")
        filename = f"resume_{clean_slug or 'candidate'}.txt"

    os.makedirs("resumes", exist_ok=True)
    target_path = os.path.join("resumes", filename)
    
    # Avoid collisions
    counter = 1
    base_stem, base_ext = os.path.splitext(target_path)
    while os.path.exists(target_path):
        target_path = f"{base_stem}_{counter}{base_ext}"
        counter += 1

    # Prepend candidate name if not explicitly at top
    full_text = cand_content
    if cand_name and not cand_content.startswith(cand_name):
        full_text = f"{cand_name}\n\n{cand_content}"

    with open(target_path, "w", encoding="utf-8") as f:
        f.write(full_text)

    res = run_screening_pipeline()
    return jsonify({
        "status": "success",
        "message": f"Candidate resume '{os.path.basename(target_path)}' created and evaluated.",
        "candidates": res.get("candidates", [])
    })


@app.route("/api/resumes", methods=["GET"])
def list_resumes():
    """Returns a list of all resume files in the resumes/ folder."""
    resumes_dir = "resumes"
    if not os.path.exists(resumes_dir):
        return jsonify({"status": "success", "files": []})

    files_data = []
    for f in os.listdir(resumes_dir):
        fpath = os.path.join(resumes_dir, f)
        if os.path.isfile(fpath):
            ext = os.path.splitext(f)[1].lower()
            if ext in [".txt", ".pdf", ".docx"]:
                size_kb = round(os.path.getsize(fpath) / 1024, 1)
                files_data.append({
                    "filename": f,
                    "format": ext.replace(".", "").upper(),
                    "size_kb": size_kb
                })

    return jsonify({"status": "success", "files": files_data})


@app.route("/api/resume/<filename>", methods=["DELETE"])
def delete_resume(filename):
    """Deletes a specific resume from resumes/ folder and database, then re-ranks."""
    safe_name = os.path.basename(filename)
    target_path = os.path.join("resumes", safe_name)
    
    # Delete from database
    database.delete_resume_from_db(safe_name)

    if os.path.exists(target_path):
        try:
            os.remove(target_path)
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    res = run_screening_pipeline()
    return jsonify({
        "status": "success",
        "message": f"Deleted '{safe_name}' from folder and database.",
        "candidates": res.get("candidates", [])
    })


@app.route("/api/resumes/clear", methods=["POST"])
def clear_all_resumes():
    """Deletes all resumes from resumes/ folder and database to start fresh."""
    # Clear database records
    database.clear_all_resumes_from_db()

    resumes_dir = "resumes"
    if os.path.exists(resumes_dir):
        for f in os.listdir(resumes_dir):
            fpath = os.path.join(resumes_dir, f)
            if os.path.isfile(fpath):
                try:
                    os.remove(fpath)
                except Exception:
                    pass

    res = run_screening_pipeline()
    return jsonify({
        "status": "success",
        "message": "All resumes cleared from folder and database. You can now upload your own candidates.",
        "candidates": res.get("candidates", [])
    })


@app.route("/api/database/records", methods=["GET"])
def get_db_records():
    """Returns stored resumes and evaluations from SQLite database."""
    resumes_list = database.get_all_resumes_from_db()
    evaluations_list = database.get_latest_evaluations_from_db()
    return jsonify({
        "status": "success",
        "database": "resumes.db",
        "total_resumes": len(resumes_list),
        "total_evaluations": len(evaluations_list),
        "resumes": resumes_list,
        "evaluations": evaluations_list
    })


@app.route("/api/resumes/restore", methods=["POST"])
def restore_sample_resumes():
    """Restores the default 12 sample resumes."""
    try:
        from sample_data_generator import generate_sample_resumes
        generate_sample_resumes("resumes")
        res = run_screening_pipeline()
        return jsonify({
            "status": "success",
            "message": "12 sample resumes restored and scored.",
            "candidates": res.get("candidates", [])
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


def compute_analytics(candidates: List[Dict[str, Any]], jd_info: Dict[str, Any]) -> Dict[str, Any]:
    """Computes aggregated executive analytics across applicant talent pool."""
    total_candidates = len(candidates)
    if total_candidates == 0:
        return {
            "total_candidates": 0,
            "avg_score": 0.0,
            "highest_score": 0.0,
            "lowest_score": 0.0,
            "strong_matches": 0,
            "moderate_matches": 0,
            "weak_matches": 0,
            "top_skills": [],
            "missing_skills": [],
            "experience_buckets": {},
            "score_histogram": {}
        }

    scores = [c["final_score"] for c in candidates]
    avg_score = round(sum(scores) / total_candidates, 1)
    strong = sum(1 for s in scores if s >= 70)
    moderate = sum(1 for s in scores if 45 <= s < 70)
    weak = sum(1 for s in scores if s < 45)

    # Skill counts
    skill_counts = {}
    for c in candidates:
        for sk in c.get("extracted_skills", []):
            skill_counts[sk] = skill_counts.get(sk, 0) + 1

    req_skills = set(jd_info.get("required_skills", []))
    sorted_skills = sorted(
        [
            {
                "skill": sk,
                "count": count,
                "percentage": round((count / total_candidates) * 100, 1),
                "is_required": sk in req_skills
            }
            for sk, count in skill_counts.items()
        ],
        key=lambda x: (x["is_required"], x["count"]),
        reverse=True
    )

    # Missing required skills counts
    missing_counts = {}
    for c in candidates:
        for ms in c.get("missing_skills", []):
            missing_counts[ms] = missing_counts.get(ms, 0) + 1

    sorted_missing = sorted(
        [
            {
                "skill": sk,
                "count": count,
                "percentage": round((count / total_candidates) * 100, 1)
            }
            for sk, count in missing_counts.items()
        ],
        key=lambda x: x["count"],
        reverse=True
    )

    # Experience distribution
    exp_buckets = {
        "< 1 Year": 0,
        "1 - 2 Years": 0,
        "2 - 4 Years": 0,
        "4+ Years": 0
    }
    for c in candidates:
        exp_str = c.get("extracted_experience", "0")
        try:
            match = re.findall(r"[\d\.]+", exp_str)
            val = float(match[0]) if match else 0.0
        except Exception:
            val = 0.0
        if val < 1.0:
            exp_buckets["< 1 Year"] += 1
        elif val < 2.0:
            exp_buckets["1 - 2 Years"] += 1
        elif val <= 4.0:
            exp_buckets["2 - 4 Years"] += 1
        else:
            exp_buckets["4+ Years"] += 1

    # Score distribution histogram
    score_hist = {
        "0-20%": 0,
        "21-40%": 0,
        "41-60%": 0,
        "61-80%": 0,
        "81-100%": 0
    }
    for s in scores:
        if s <= 20:
            score_hist["0-20%"] += 1
        elif s <= 40:
            score_hist["21-40%"] += 1
        elif s <= 60:
            score_hist["41-60%"] += 1
        elif s <= 80:
            score_hist["61-80%"] += 1
        else:
            score_hist["81-100%"] += 1

    return {
        "total_candidates": total_candidates,
        "avg_score": avg_score,
        "highest_score": max(scores),
        "lowest_score": min(scores),
        "strong_matches": strong,
        "moderate_matches": moderate,
        "weak_matches": weak,
        "top_skills": sorted_skills[:14],
        "missing_skills": sorted_missing[:8],
        "experience_buckets": exp_buckets,
        "score_histogram": score_hist
    }


@app.route("/api/analytics", methods=["GET"])
def get_analytics():
    """Returns aggregated analytics across all candidates."""
    global LATEST_RESULTS
    if not LATEST_RESULTS["candidates"]:
        run_screening_pipeline()
    stats = compute_analytics(LATEST_RESULTS["candidates"], LATEST_RESULTS.get("jd") or {})
    return jsonify({
        "status": "success",
        "data": stats
    })


@app.route("/api/export/csv")
def export_csv():
    """Downloads the ranked candidates CSV file."""
    csv_path = os.path.join("outputs", "ranked_candidates.csv")
    if os.path.exists(csv_path):
        return send_file(csv_path, as_attachment=True, download_name="ranked_candidates.csv")
    return jsonify({"status": "error", "message": "CSV output not found."}), 404


@app.route("/api/export/json")
def export_json():
    """Downloads the ranked candidates JSON file."""
    json_path = os.path.join("outputs", "ranked_candidates.json")
    if os.path.exists(json_path):
        return send_file(json_path, as_attachment=True, download_name="ranked_candidates.json")
    return jsonify({"status": "error", "message": "JSON output not found."}), 404


# =============================================================================
# 8. APPLICATION ENTRYPOINT
# =============================================================================

def open_browser():
    """Opens the local web application in the default web browser."""
    webbrowser.open_new("http://127.0.0.1:5000")


def print_cli_summary(res: Dict[str, Any]):
    """Prints candidate rankings to terminal."""
    candidates = res.get("candidates", [])
    print("\n" + "=" * 90)
    print(f"{'RANK':<5} | {'CANDIDATE NAME':<20} | {'SCORE':<7} | {'SKILLS (50%)':<12} | {'NLP (30%)':<10} | {'EXP':<8} | {'MATCHED SKILLS'}")
    print("-" * 90)
    for c in candidates:
        matched_str = ", ".join(c["matched_skills"]) if c["matched_skills"] else "None"
        if len(matched_str) > 28:
            matched_str = matched_str[:25] + "..."
        print(
            f"#{c['rank']:<4} | "
            f"{c['candidate_name']:<20} | "
            f"{c['final_score']:>5.1f}% | "
            f"{c['sub_scores']['skills_score_50pct']:>10.1f}% | "
            f"{c['sub_scores']['nlp_similarity_30pct']:>8.1f}% | "
            f"{c['extracted_experience']:<8} | "
            f"{matched_str}"
        )
    print("=" * 90 + "\n")


if __name__ == "__main__":
    print("\n" + "=" * 76)
    print("                 AI RESUME SCREENING AGENT (WEB APP & CLI)")
    print("=" * 76)
    print("[*] Notice: Recruiter decision-support tool. No protected attributes scored.")
    print("=" * 76 + "\n")

    # Run initial pipeline
    initial_res = run_screening_pipeline()
    print_cli_summary(initial_res)

    # Check for --cli flag
    if "--cli" in sys.argv:
        print("[*] Running in CLI mode. Exiting.")
        sys.exit(0)

    # Launch local web server and open browser
    print("[*] Starting Web Application Server on http://127.0.0.1:5000 ...")
    print("[*] Opening dashboard in your web browser...")
    threading.Timer(1.2, open_browser).start()

    # Run Flask server
    app.run(host="127.0.0.1", port=5000, debug=False)
