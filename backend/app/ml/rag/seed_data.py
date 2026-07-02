"""
Seed knowledge base for the RAG pipeline. Small and curated on purpose —
the point of this phase is proving ingestion -> retrieval -> citation works
correctly, not building a comprehensive scholarship database. Expanding this
list (or replacing it with a scraper/ETL job) is pure content work, not
architecture work, once this is verified.
"""

SEED_DOCUMENTS = [
    {
        "chroma_id": "scholarship_inspire",
        "title": "INSPIRE Scholarship for Higher Education",
        "category": "scholarship",
        "source_url": "https://online-inspire.gov.in/",
        "content": (
            "INSPIRE Scholarship for Higher Education (SHE) is a Government of India "
            "scheme offering INR 80,000 per year to students who rank in the top 1% "
            "in Class 12 board exams and pursue a Bachelor's or integrated Master's "
            "degree in Natural Sciences or core science subjects. Renewal each year "
            "depends on maintaining good academic standing."
        ),
    },
    {
        "chroma_id": "scholarship_aicte_pragati",
        "title": "AICTE Pragati Scholarship for Girls",
        "category": "scholarship",
        "source_url": "https://www.aicte-india.org/schemes/students-development-schemes",
        "content": (
            "AICTE Pragati Scholarship provides INR 50,000 per year to girl students "
            "pursuing technical diploma or degree courses in AICTE-approved "
            "institutions, limited to one girl per family with annual family income "
            "below INR 8 lakh."
        ),
    },
    {
        "chroma_id": "gov_scheme_skill_india",
        "title": "Skill India Digital Hub",
        "category": "government_scheme",
        "source_url": "https://www.skillindiadigital.gov.in/",
        "content": (
            "Skill India Digital Hub is a government platform offering free and "
            "subsidized skilling courses, apprenticeships, and certification exams "
            "across sectors including IT, healthcare, retail, and manufacturing, "
            "aimed at improving employability for students and job seekers."
        ),
    },
    {
        "chroma_id": "skill_roadmap_ai_engineer",
        "title": "Skill Roadmap: AI/ML Engineer",
        "category": "skill_roadmap",
        "source_url": None,
        "content": (
            "A typical AI/ML engineer skill progression starts with Python and "
            "data structures, then statistics and linear algebra, then core ML "
            "(scikit-learn, model evaluation), then deep learning frameworks "
            "(PyTorch or TensorFlow), then deployment skills (Docker, APIs, cloud), "
            "and finally specialization (NLP, computer vision, or LLM/agentic "
            "systems). Building 3-4 complete, deployed projects matters more than "
            "course completion certificates for hiring."
        ),
    },
    {
        "chroma_id": "skill_roadmap_fullstack",
        "title": "Skill Roadmap: Full-Stack Web Developer",
        "category": "skill_roadmap",
        "source_url": None,
        "content": (
            "A full-stack developer roadmap typically covers HTML/CSS/JavaScript "
            "fundamentals, then a frontend framework (React is currently most "
            "in-demand in the Indian market), then backend (Node.js or Python/"
            "FastAPI), databases (SQL and at least one NoSQL store), and finally "
            "deployment and DevOps basics (Docker, CI/CD, a cloud provider). A "
            "deployed portfolio of 2-3 full projects with source on GitHub is the "
            "strongest interview signal."
        ),
    },
    {
        "chroma_id": "industry_trend_indian_tech_2026",
        "title": "Indian Tech Hiring Trends",
        "category": "industry_trend",
        "source_url": None,
        "content": (
            "Indian tech hiring continues to favor candidates who can demonstrate "
            "applied AI/ML skills combined with software engineering fundamentals, "
            "rather than either in isolation. Internship-to-full-time conversion "
            "remains one of the most reliable entry paths into top-tier product "
            "companies, making early, high-quality internship experience "
            "disproportionately valuable for students still in college."
        ),
    },
    {
        "chroma_id": "university_iit_btech_cs",
        "title": "IIT B.Tech Computer Science Admissions",
        "category": "university",
        "source_url": None,
        "content": (
            "Admission to B.Tech Computer Science at an IIT requires qualifying "
            "JEE Advanced after JEE Main, with seat allotment through JoSAA based "
            "on category-wise rank. Lateral entry from other engineering "
            "disciplines or institutions into IIT CS programs is not generally "
            "available; students typically transfer specialization via electives "
            "or postgraduate study instead."
        ),
    },
    {
        "chroma_id": "interview_prep_dsa",
        "title": "DSA Interview Preparation Strategy",
        "category": "interview_prep",
        "source_url": None,
        "content": (
            "Effective DSA interview preparation prioritizes pattern recognition "
            "(sliding window, two pointers, BFS/DFS, dynamic programming) over "
            "memorizing individual problems. Solving 150-200 well-chosen problems "
            "across these patterns, with a focus on explaining the approach out "
            "loud before coding, generally produces stronger interview performance "
            "than solving 500 problems without a structured pattern review."
        ),
    },
]
