"""
Sample Data Generator for Resume Screening Agent
------------------------------------------------
Generates a realistic batch of fictional, anonymized candidate resumes across
multiple file formats (.txt, .docx, .pdf) in the 'resumes/' directory.
"""

import os
import sys

# Ensure docx is available for generating .docx resumes
try:
    import docx
except ImportError:
    docx = None

def create_pdf(filepath: str, title: str, text_content: str):
    """
    Creates a valid standard PDF 1.4 file containing the candidate's resume text.
    Uses pure Python byte streaming to avoid unnecessary external heavy dependencies,
    fully compatible with PyPDF2 text extraction.
    """
    lines = text_content.strip().split("\n")
    cleaned_lines = []
    for line in lines:
        # Sanitize for PDF literal strings
        sanitized = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        cleaned_lines.append(sanitized)

    # Build PDF content stream
    content_stream_parts = ["BT", "/F1 10 Tf", "50 750 Td", "13 TL"]
    for i, line in enumerate(cleaned_lines):
        if i == 0:
            content_stream_parts.append(f"({line}) Tj")
        else:
            content_stream_parts.append(f"T* ({line}) Tj")
    content_stream_parts.append("ET")
    content_stream = "\n".join(content_stream_parts)
    stream_bytes = content_stream.encode("latin-1", errors="replace")
    stream_len = len(stream_bytes)

    # Assemble PDF objects
    obj1 = b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    obj2 = b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    obj3 = b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
    obj4 = b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    obj5_header = f"5 0 obj\n<< /Length {stream_len} >>\nstream\n".encode("latin-1")
    obj5_footer = b"\nendstream\nendobj\n"
    obj5 = obj5_header + stream_bytes + obj5_footer

    header = b"%PDF-1.4\n"
    offsets = [0]
    body = b""

    for obj in [obj1, obj2, obj3, obj4, obj5]:
        offsets.append(len(header) + len(body))
        body += obj

    xref_offset = len(header) + len(body)
    xref = f"xref\n0 6\n0000000000 65535 f \n".encode("latin-1")
    for off in offsets[1:]:
        xref += f"{off:010d} 00000 n \n".encode("latin-1")

    trailer = f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("latin-1")

    with open(filepath, "wb") as f:
        f.write(header + body + xref + trailer)

def create_docx(filepath: str, title: str, text_content: str):
    """
    Creates a formatted .docx document using python-docx.
    """
    if docx is None:
        # Fallback to TXT if docx is somehow not installed
        with open(filepath.replace(".docx", ".txt"), "w", encoding="utf-8") as f:
            f.write(text_content)
        return

    doc = docx.Document()
    lines = text_content.strip().split("\n")
    
    # Title / Candidate Name Header
    if lines:
        p_title = doc.add_paragraph()
        run = p_title.add_run(lines[0])
        run.bold = True
        run.font.size = docx.shared.Pt(16)
    
    for line in lines[1:]:
        line_str = line.strip()
        if not line_str:
            continue
        if line_str.startswith("SUMMARY:") or line_str.startswith("SKILLS:") or line_str.startswith("EXPERIENCE:") or line_str.startswith("EDUCATION:"):
            p = doc.add_paragraph()
            run = p.add_run(line_str)
            run.bold = True
            run.font.size = docx.shared.Pt(12)
        else:
            doc.add_paragraph(line_str)

    doc.save(filepath)

def create_txt(filepath: str, text_content: str):
    """
    Creates a standard .txt resume file.
    """
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(text_content)

# Fictional Candidate Resumes
CANDIDATES = [
    {
        "filename": "resume_alex_morgan.txt",
        "format": "txt",
        "content": """Alex Morgan
Email: alex.morgan@email.com | Phone: (555) 019-2834 | Location: Austin, TX
LinkedIn: linkedin.com/in/alex-morgan-sample | GitHub: github.com/alexmorgan-dev

SUMMARY:
Results-driven Python Developer and Data Analyst with 3 years of experience developing automated ETL data pipelines, processing complex datasets with Pandas and SQL, building REST APIs, and producing interactive data visualizations.

SKILLS:
- Programming & Scripting: Python, SQL, Bash
- Data Libraries & Tools: Pandas, NumPy, Data Visualization, Matplotlib, Seaborn
- Engineering & Web: REST APIs, Flask, Git, Docker, Linux
- Databases: PostgreSQL, MySQL, SQLite

PROFESSIONAL EXPERIENCE:
Junior Data Analyst & Python Developer | DataSphere Corp | 2021 - 2024 (3 years)
- Developed and optimized automated data ingestion pipelines using Python, SQL, and Pandas, reducing processing time by 35%.
- Designed and maintained internal REST APIs to deliver structured analytics data to front-end dashboard applications.
- Created insightful charts and reports using Data Visualization libraries (Matplotlib, Seaborn) for executive leadership.
- Managed collaborative codebase workflows using Git version control and participated in sprint reviews.

EDUCATION & CERTIFICATIONS:
- Bachelor of Science in Computer Science | University of Texas (2017 - 2021)
- Python for Data Science Certificate (IBM)
"""
    },
    {
        "filename": "resume_priya_sharma.docx",
        "format": "docx",
        "content": """Priya Sharma
Email: priya.sharma@email.com | Phone: (555) 012-3490 | Location: Chicago, IL
Portfolio: priyasharma-analytics.io

SUMMARY:
Data Analyst with 2.5 years of industry experience turning raw business data into actionable insights using Python, SQL, Pandas, and interactive Data Visualization tools. Proficient in version control with Git and connecting data workflows with REST APIs.

SKILLS:
- Core Languages: Python, SQL
- Data Analysis: Pandas, NumPy, Data Visualization, Power BI, Excel
- Frameworks & APIs: REST APIs, FastAPI
- Version Control & Tools: Git, GitHub, Jira

WORK EXPERIENCE:
Data Analyst | Insight Dynamics | 2022 - Present (2.5 years)
- Utilized Python and Pandas to clean, aggregate, and validate multi-million row datasets from SQL relational databases.
- Connected business analytics workflows to cloud data sources through custom REST APIs.
- Designed comprehensive executive dashboards using Data Visualization and Power BI, enabling data-driven decisions.
- Maintained code repositories using Git and automated routine weekly report generation.

EDUCATION & CERTIFICATION:
- Bachelor of Technology in Information Technology | Illinois Tech (2018 - 2022)
- Microsoft Certified: Power BI Data Analyst Associate
"""
    },
    {
        "filename": "resume_marcus_vance.pdf",
        "format": "pdf",
        "content": """Marcus Vance
Email: marcus.vance@email.com | Phone: (555) 301-4492 | Location: Seattle, WA

PROFESSIONAL SUMMARY:
Accomplished Python Engineer & Analytics Specialist with 4 years of experience delivering robust data engineering pipelines, REST APIs, and analytical models. High proficiency in Python, SQL, Pandas, Git, and Data Visualization.

TECHNICAL SKILLS:
- Languages: Python, SQL, R
- Data Tools: Pandas, NumPy, Data Visualization, Tableau, Matplotlib
- Backend & Cloud: REST APIs, Django, Docker, AWS, Git

EXPERIENCE:
Python Data Developer | CloudMetrics Inc | 2020 - 2024 (4 years)
- Built enterprise-grade data transformation scripts in Python leveraging Pandas for tabular data manipulation.
- Wrote high-performance SQL queries across PostgreSQL and Snowflake databases.
- Developed scalable REST APIs for internal microservices data interchange.
- Implemented Data Visualization dashboards tracking real-time system performance and business metrics.
- Enforced strict Git version control and code quality practices across a team of 6 engineers.

EDUCATION:
- Master of Science in Data Science | University of Washington (2018 - 2020)
- Bachelor of Science in Information Systems | Washington State University (2014 - 2018)
- AWS Certified Cloud Practitioner
"""
    },
    {
        "filename": "resume_rachel_green.docx",
        "format": "docx",
        "content": """Rachel Green
Email: rachel.green@email.com | Phone: (555) 774-8832 | Location: Boston, MA

PROFESSIONAL PROFILE:
Dedicated Python Developer and Data Analyst with 3 years of hands-on experience in structured data extraction, database modeling, and analytical reporting. Proficient in Python, SQL, Pandas, Git, Data Visualization, and REST APIs.

TECHNICAL SKILLS:
- Programming: Python, SQL
- Data Manipulation & Viz: Pandas, NumPy, Data Visualization, Seaborn, Matplotlib
- Web & Tools: REST APIs, Flask, Git, Docker, Agile/Scrum

EXPERIENCE:
Junior Python Developer | Apex Analytics | 2021 - 2024 (3 years)
- Developed and maintained data processing pipelines using Python, Pandas, and SQL.
- Created REST APIs to expose analytics data to external client portals.
- Authored custom Data Visualization modules to highlight customer retention trends.
- Utilized Git for version control, branching, and team pull requests.

EDUCATION:
- Bachelor of Science in Computer Information Systems | Boston University (2017 - 2021)
- Certified Python Developer (Python Institute)
"""
    },
    {
        "filename": "resume_elena_rostova.txt",
        "format": "txt",
        "content": """Elena Rostova
Email: elena.rostova@email.com | Phone: (555) 234-5678 | Location: Denver, CO

SUMMARY:
Junior Developer with 1.5 years of experience in Python scripting, SQL database operations, and data transformation using Pandas. Strong mathematical background and disciplined use of Git.

TECHNICAL SKILLS:
- Languages: Python, SQL
- Libraries: Pandas, NumPy, Scipy
- Tools: Git, Jupyter Notebooks, VS Code, Linux

EXPERIENCE:
Junior Python Programmer | Rocky Mountain Tech | 2023 - 2024 (1.5 years)
- Wrote Python scripts to clean and transform transaction datasets with Pandas.
- Executed SQL queries and database updates for weekly client reports.
- Used Git for source control and collaboration with senior developers.

EDUCATION:
- Bachelor of Science in Mathematics | University of Colorado (2019 - 2023)
"""
    },
    {
        "filename": "resume_david_kim.docx",
        "format": "docx",
        "content": """David Kim
Email: david.kim@email.com | Phone: (555) 888-9900 | Location: New York, NY

SUMMARY:
Business Intelligence Analyst with 2 years of experience crafting interactive dashboards and SQL queries. Skilled in Python basics, Data Visualization, Tableau, and Excel reporting.

SKILLS:
- Tools: SQL, Tableau, Power BI, Excel, Data Visualization
- Programming: Python (Basics), R
- Workflow: Jira, Agile, Git basics

EXPERIENCE:
BI Analyst | Manhattan Finance Group | 2022 - 2024 (2 years)
- Built commercial Data Visualization reports in Tableau and Excel for business stakeholders.
- Queried financial databases using SQL to extract monthly revenue KPIs.
- Wrote basic Python automation scripts to format spreadsheet reports.

EDUCATION:
- Bachelor of Arts in Economics | New York University (2018 - 2022)
- Tableau Desktop Specialist Certification
"""
    },
    {
        "filename": "resume_sarah_jenkins.pdf",
        "format": "pdf",
        "content": """Sarah Jenkins
Email: sarah.jenkins@email.com | Phone: (555) 443-2211 | Location: San Francisco, CA

SUMMARY:
Junior Backend Software Engineer with 2 years of experience developing REST APIs and web services using Python, Flask, and Django. Regular user of Git version control and PostgreSQL.

SKILLS:
- Backend: Python, REST APIs, Flask, Django, FastAPI
- Database: PostgreSQL, Redis
- Tools: Git, Docker, Postman, Linux

EXPERIENCE:
Junior Backend Developer | BayArea Web Apps | 2022 - 2024 (2 years)
- Built and documented microservice REST APIs in Python using Flask and FastAPI.
- Maintained source code repositories and CI/CD triggers with Git.
- Implemented secure API endpoints and database ORM queries.

EDUCATION:
- Bachelor of Science in Software Engineering | San Jose State University (2018 - 2022)
"""
    },
    {
        "filename": "resume_jordan_lee.txt",
        "format": "txt",
        "content": """Jordan Lee
Email: jordan.lee@email.com | Phone: (555) 912-8834 | Location: Atlanta, GA

SUMMARY:
Aspiring Data Analyst and recent bootcamp graduate with 1 year of project experience in Python, SQL, and Pandas. Passionate about transitioning from healthcare into data analytics.

SKILLS:
- Core: Python, SQL, Pandas
- Data: Excel, Statistics, Data Cleaning
- Other: Jupyter Notebooks

EXPERIENCE:
Data Analytics Intern | HealthData Labs | 2023 - 2024 (1 year)
- Applied Python and Pandas to clean clinical survey datasets.
- Executed exploratory SQL queries to identify patient cohort statistics.

EDUCATION & TRAINING:
- Professional Certificate in Data Analytics (6-month intensive bootcamp) (2023)
- Bachelor of Science in Biology | Emory University (2017 - 2021)
"""
    },
    {
        "filename": "resume_liam_oconnor.pdf",
        "format": "pdf",
        "content": """Liam O'Connor
Email: liam.oconnor@email.com | Phone: (555) 678-1234 | Location: Philadelphia, PA

SUMMARY:
Motivated recent Computer Science graduate with 0.5 years of internship experience in Python development, Pandas data handling, SQL database fundamentals, and Git.

SKILLS:
- Programming: Python, SQL, C++
- Libraries: Pandas, NumPy
- Tools: Git, GitHub, VS Code

EXPERIENCE:
Software Engineering Intern | Keystone Tech | Summer 2023 (0.5 years)
- Assisted engineering team with Python automation scripts and basic Pandas data transformation.
- Wrote basic SQL queries and tracked bug fixes in Git repository.

EDUCATION:
- Bachelor of Science in Computer Science | Temple University (2020 - 2024)
"""
    },
    {
        "filename": "resume_carlos_mendez.docx",
        "format": "docx",
        "content": """Carlos Mendez
Email: carlos.mendez@email.com | Phone: (555) 321-9876 | Location: Miami, FL

PROFESSIONAL SUMMARY:
Creative Frontend Web Developer with 3 years of experience crafting responsive web interfaces, UI components, and modern single-page applications.

SKILLS:
- Frontend: HTML5, CSS3, JavaScript, TypeScript, React, Redux, Tailwind CSS
- Tools: Git, Webpack, Figma, NPM, VS Code

EXPERIENCE:
Frontend Developer | Coastal Digital Studio | 2021 - 2024 (3 years)
- Built interactive client web applications using React, HTML5, and Tailwind CSS.
- Collaborated with UI/UX designers in Figma to implement pixel-perfect web pages.
- Managed frontend component libraries and code versions using Git.

EDUCATION:
- Bachelor of Science in Computer Science | Florida International University (2017 - 2021)
"""
    },
    {
        "filename": "resume_emily_watson.txt",
        "format": "txt",
        "content": """Emily Watson
Email: emily.watson@email.com | Phone: (555) 777-6655 | Location: Portland, OR
Portfolio: emilywatson-design.com

SUMMARY:
Senior Visual & Graphic Designer with 4 years of experience specializing in branding, digital illustration, marketing graphics, and UI design assets.

SKILLS:
- Design Tools: Adobe Photoshop, Adobe Illustrator, Figma, InDesign, After Effects
- Core Competencies: UI/UX Design, Typography, Color Theory, Brand Identity, Motion Graphics

EXPERIENCE:
Graphic & Brand Designer | Creative Flow Agency | 2020 - 2024 (4 years)
- Designed visual identities, logo marks, and promotional brand collateral for 30+ commercial clients.
- Created digital advertising banners, website illustrations, and Figma mockups.
- Coordinated with marketing directors to maintain visual consistency across all channels.

EDUCATION:
- Bachelor of Arts in Graphic Design | Portland State University (2016 - 2020)
"""
    },
    {
        "filename": "resume_michael_chang.pdf",
        "format": "pdf",
        "content": """Michael Chang
Email: michael.chang@email.com | Phone: (555) 999-1122 | Location: San Diego, CA

SUMMARY:
Digital Marketing Specialist with 5 years of experience driving paid acquisition, search engine optimization (SEO), and conversion rate optimization campaigns.

SKILLS:
- Marketing: SEO, SEM, Google Ads, Meta Ads, Email Marketing
- Analytics: Google Analytics 4, SEMrush, HubSpot, Content Strategy
- Soft Skills: Campaign Strategy, Copywriting, Project Management

EXPERIENCE:
Digital Marketing Manager | GrowthPulse Media | 2019 - 2024 (5 years)
- Planned and executed digital advertising campaigns across Google Search and social media channels.
- Optimized website landing page copy and SEO metadata, increasing organic traffic by 45%.
- Analyzed marketing funnel performance and generated weekly lead generation reports in Google Analytics.

EDUCATION:
- Bachelor of Business Administration (B.B.A.) in Marketing | San Diego State University (2015 - 2019)
- Google Ads & Google Analytics Certified
"""
    }
]

def generate_sample_resumes(output_dir="resumes"):
    """
    Generates all sample resumes into the target directory.
    """
    os.makedirs(output_dir, exist_ok=True)
    print(f"[*] Generating {len(CANDIDATES)} sample resumes in '{output_dir}'...")

    for cand in CANDIDATES:
        filepath = os.path.join(output_dir, cand["filename"])
        fmt = cand["format"]
        
        if fmt == "txt":
            create_txt(filepath, cand["content"])
        elif fmt == "docx":
            create_docx(filepath, cand["filename"], cand["content"])
        elif fmt == "pdf":
            create_pdf(filepath, cand["filename"], cand["content"])
        
        print(f"  [+] Created {cand['filename']} ({fmt.upper()})")

    print(f"[OK] Successfully generated {len(CANDIDATES)} resumes in '{output_dir}'.\n")

if __name__ == "__main__":
    generate_sample_resumes()
