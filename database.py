"""
=============================================================================
                 RESUME SCREENING AGENT - DATABASE LAYER
=============================================================================
SQLite Database persistence layer for candidate resumes, extracted qualifications,
and scoring evaluations.
=============================================================================
"""

import sqlite3
import os
import json
from datetime import datetime
from typing import Dict, List, Any, Optional

DB_PATH = "resumes.db"


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Returns a connection to the SQLite database with dict row factory."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_PATH):
    """Initializes SQLite database schema and tables."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Table 1: Resumes repository
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE NOT NULL,
            candidate_name TEXT NOT NULL,
            skills TEXT,
            experience_years REAL DEFAULT 0.0,
            education TEXT,
            raw_text TEXT,
            file_format TEXT,
            file_size_kb REAL DEFAULT 0.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table 2: Candidate Evaluations & Ranking History
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER,
            filename TEXT NOT NULL,
            candidate_name TEXT NOT NULL,
            final_score REAL NOT NULL,
            skills_score REAL NOT NULL,
            nlp_score REAL NOT NULL,
            experience_score REAL NOT NULL,
            education_score REAL NOT NULL,
            matched_skills TEXT,
            missing_skills TEXT,
            extracted_experience TEXT,
            extracted_education TEXT,
            rank INTEGER,
            explanation TEXT,
            evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (resume_id) REFERENCES resumes (id) ON DELETE CASCADE
        )
    """)

    # Table 3: Job Descriptions History
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS job_descriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            raw_text TEXT NOT NULL,
            required_skills TEXT,
            min_experience REAL DEFAULT 0.0,
            required_education TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def save_resume_to_db(candidate_data: Dict[str, Any], db_path: str = DB_PATH) -> int:
    """
    Saves or updates a candidate resume in the database.
    Returns the resume ID.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()

    filename = candidate_data.get("filename", "unknown.txt")
    candidate_name = candidate_data.get("name", "Anonymous Candidate")
    skills_json = json.dumps(candidate_data.get("skills", []))
    exp_years = candidate_data.get("experience_years", 0.0)
    education = candidate_data.get("education", "")
    raw_text = candidate_data.get("text", "")
    file_format = os.path.splitext(filename)[1].replace(".", "").upper()

    file_size_kb = 0.0
    fpath = candidate_data.get("file_path", "")
    if fpath and os.path.exists(fpath):
        file_size_kb = round(os.path.getsize(fpath) / 1024, 1)

    cursor.execute("""
        INSERT INTO resumes (
            filename, candidate_name, skills, experience_years,
            education, raw_text, file_format, file_size_kb, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(filename) DO UPDATE SET
            candidate_name = excluded.candidate_name,
            skills = excluded.skills,
            experience_years = excluded.experience_years,
            education = excluded.education,
            raw_text = excluded.raw_text,
            file_format = excluded.file_format,
            file_size_kb = excluded.file_size_kb,
            updated_at = CURRENT_TIMESTAMP
    """, (
        filename, candidate_name, skills_json, exp_years,
        education, raw_text, file_format, file_size_kb
    ))

    conn.commit()
    resume_id = cursor.lastrowid
    conn.close()
    return resume_id


def save_evaluations_to_db(scored_candidates: List[Dict[str, Any]], db_path: str = DB_PATH):
    """
    Saves the latest evaluation and ranking results to the evaluations table.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Clear previous evaluations to maintain current rankings snapshot
    cursor.execute("DELETE FROM evaluations")

    for c in scored_candidates:
        fname = c.get("filename", "")
        # Lookup resume ID
        cursor.execute("SELECT id FROM resumes WHERE filename = ?", (fname,))
        row = cursor.fetchone()
        resume_id = row["id"] if row else None

        sub = c.get("sub_scores", {})
        cursor.execute("""
            INSERT INTO evaluations (
                resume_id, filename, candidate_name, final_score,
                skills_score, nlp_score, experience_score, education_score,
                matched_skills, missing_skills, extracted_experience,
                extracted_education, rank, explanation
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            resume_id,
            fname,
            c.get("candidate_name", ""),
            c.get("final_score", 0.0),
            sub.get("skills_score_50pct", 0.0),
            sub.get("nlp_similarity_30pct", 0.0),
            sub.get("experience_score_15pct", 0.0),
            sub.get("education_score_5pct", 0.0),
            ", ".join(c.get("matched_skills", [])),
            ", ".join(c.get("missing_skills", [])),
            c.get("extracted_experience", ""),
            c.get("extracted_education", ""),
            c.get("rank", 0),
            c.get("explanation", "")
        ))

    conn.commit()
    conn.close()


def save_job_description_to_db(jd_info: Dict[str, Any], db_path: str = DB_PATH) -> int:
    """Saves the current Job Description to the database."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO job_descriptions (
            title, raw_text, required_skills, min_experience, required_education
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        "Job Description",
        jd_info.get("text", ""),
        ", ".join(jd_info.get("required_skills", [])),
        jd_info.get("min_experience_years", 0.0),
        jd_info.get("required_education", "")
    ))

    conn.commit()
    jd_id = cursor.lastrowid
    conn.close()
    return jd_id


def get_all_resumes_from_db(db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    """Retrieves all stored resumes from the database."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM resumes ORDER BY created_at DESC")
    rows = cursor.fetchall()
    res = [dict(row) for row in rows]
    conn.close()
    return res


def get_latest_evaluations_from_db(db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    """Retrieves the latest candidate evaluations from the database sorted by rank."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM evaluations ORDER BY rank ASC")
    rows = cursor.fetchall()
    res = [dict(row) for row in rows]
    conn.close()
    return res


def delete_resume_from_db(filename: str, db_path: str = DB_PATH):
    """Deletes a resume and its evaluations from the database."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM resumes WHERE filename = ?", (filename,))
    cursor.execute("DELETE FROM evaluations WHERE filename = ?", (filename,))
    conn.commit()
    conn.close()


def clear_all_resumes_from_db(db_path: str = DB_PATH):
    """Clears all resumes and evaluations from the database."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM resumes")
    cursor.execute("DELETE FROM evaluations")
    conn.commit()
    conn.close()
