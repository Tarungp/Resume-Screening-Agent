# Scoring Methodology & Evaluation Framework

This document outlines the deterministic, explainable mathematical scoring framework used by the **Resume Screening Agent** to evaluate and rank candidate resumes against a target Job Description (JD).

---

## 1. Overview of Scoring Weights

The final candidate relevance score is computed on a **0 to 100 percentage scale** based on four key pillars:

| Component | Weight | Focus Area | Calculation Technique |
| :--- | :---: | :--- | :--- |
| **1. Required Skills Match** | **50%** | Hard technical & analytical skills | Exact token & boundary-safe set intersection |
| **2. NLP Text Similarity** | **30%** | Semantic & contextual job alignment | TF-IDF Vectorization + Cosine Similarity |
| **3. Relevant Work Experience** | **15%** | Career tenure vs. job requirement | Linear scaling capped at 100% |
| **4. Education & Certifications** | **5%** | Academic degrees & credentials | Categorical qualification match |

$$\text{Final Score} = (0.50 \times \text{Skills}) + (0.30 \times \text{NLP}) + (0.15 \times \text{Experience}) + (0.05 \times \text{Education})$$

---

## 2. Mathematical Formulations

### Component 1: Required Skills Match (50% Weight)
Skills represent the foundational qualification for technical roles. The agent extracts all required skills from the Job Description and identifies matching skills present in the resume.

$$\text{Skills Score} = \left( \frac{|\mathcal{S}_{\text{candidate}} \cap \mathcal{S}_{\text{required}}|}{|\mathcal{S}_{\text{required}}|} \right) \times 100$$

Where:
- $\mathcal{S}_{\text{required}}$ is the set of required skills declared in the Job Description.
- $\mathcal{S}_{\text{candidate}}$ is the set of skills extracted from the candidate's resume.
- If no specific skills are mandated in the JD, default $\text{Skills Score} = 100.0$.

---

### Component 2: NLP Semantic Similarity (30% Weight)
To measure how well the overall language, domain terminology, project context, and responsibilities in the resume align with the Job Description, we compute Term Frequency-Inverse Document Frequency (TF-IDF) vectors with Cosine Similarity.

1. **TF-IDF Vectorization**:
   The corpus is assembled as $\mathcal{C} = [\text{JD}, \text{Resume}_1, \text{Resume}_2, \dots, \text{Resume}_N]$.
   Unigrams and bigrams $(1, 2)$ are extracted with standard English stop words removed.

2. **Cosine Similarity**:
   $$\text{Cosine Similarity}(\vec{u}_{\text{JD}}, \vec{v}_{\text{Resume}}) = \frac{\vec{u}_{\text{JD}} \cdot \vec{v}_{\text{Resume}}}{\|\vec{u}_{\text{JD}}\| \|\vec{v}_{\text{Resume}}\|}$$

3. **Sub-Score Conversion**:
   $$\text{NLP Score} = \min(100.0, \max(0.0, \text{Cosine Similarity} \times 100))$$

---

### Component 3: Relevant Work Experience (15% Weight)
Experience is evaluated against the minimum years required in the Job Description ($Y_{\text{req}}$).

$$\text{Experience Score} = \begin{cases} 
100.0 & \text{if } Y_{\text{cand}} \ge Y_{\text{req}} \\
\left( \frac{Y_{\text{cand}}}{Y_{\text{req}}} \right) \times 100 & \text{if } 0 \le Y_{\text{cand}} < Y_{\text{req}} \\
100.0 & \text{if } Y_{\text{req}} \le 0 
\end{cases}$$

Where:
- $Y_{\text{cand}}$ = Extracted candidate years of experience.
- $Y_{\text{req}}$ = Minimum years required by the Job Description.

---

### Component 4: Education & Certifications (5% Weight)
Evaluates academic credentials and professional certifications against baseline expectations:

- **100.0 Points**: Ph.D., Master's Degree (M.S., M.Tech, MBA, MCA), or Bachelor's Degree (B.S., B.Tech, B.E., B.A.).
- **75.0 Points**: Associate Degree, Diploma, or verified Professional Certificates / Bootcamps.
- **40.0 Points**: Unspecified or alternative educational backgrounds.

---

## 3. Worked Example Calculation

Consider a Job Description requiring:
- **Skills**: `[Python, SQL, Pandas, Git, Data Visualization, REST APIs]` (Total = 6)
- **Experience**: `2.0 years`
- **Education**: `Bachelor's Degree`

### Candidate: *Alex Morgan*
- **Extracted Skills**: Python, SQL, Pandas, Git, Data Visualization, REST APIs (6/6 matched)
  $$\text{Skills Score} = \left(\frac{6}{6}\right) \times 100 = 100.0\%$$
- **NLP Cosine Similarity**: $0.785$
  $$\text{NLP Score} = 0.785 \times 100 = 78.5\%$$
- **Experience**: $3.0\text{ years}$ (Exceeds $2.0\text{ years}$)
  $$\text{Experience Score} = 100.0\%$$
- **Education**: Bachelor of Science in Computer Science
  $$\text{Education Score} = 100.0\%$$

### Composite Score:
$$\text{Final Score} = (0.50 \times 100.0) + (0.30 \times 78.5) + (0.15 \times 100.0) + (0.05 \times 100.0)$$
$$\text{Final Score} = 50.0 + 23.55 + 15.0 + 5.0 = \mathbf{93.55\%}$$

---

## 4. Edge-Case Handling & Robustness

1. **Unreadable or Corrupted Files**: Handled with `try-except` blocks. Problematic files are logged as warnings and skipped without crashing the screening batch.
2. **Missing Sections**: If candidate resumes omit explicit degree titles or experience statements, fallback defaults prevent score breakdown failures.
3. **Punctuation in Skills**: Boundary-safe regex patterns correctly parse complex tokens such as `C++`, `C#`, `.NET`, `Node.js`, and `REST APIs`.
4. **Anonymized Names**: When names are not explicitly isolated in resume headers, the system cleans the file basename as a clean fallback.

---

## 5. Limitations & Ethical AI Guidelines

### Recruiter Decision-Support Tool
> [!IMPORTANT]
> This system is designed as an **assistive prioritization tool** to help recruiters organize and review large applicant pools. It is **not** an automated hiring or rejection decision-maker. Human recruiters must review candidate profiles before making interview or employment decisions.

### Fairness & Anti-Bias Principles
- **No Protected Attributes Used**: The scoring algorithm does not extract, evaluate, or weight age, gender, race, religion, caste, nationality, disability, marital status, or photographs.
- **Explainability**: Every candidate receives a complete, transparent score breakdown and natural language reasoning string explaining the match.
