# ── parser/resume_parser.py ────────────────────────────────────────────────
# Extracts skills, job titles, education and experience from a resume PDF.
#
# Pipeline:
#   PDF file → pymupdf extracts raw text → Claude API extracts structured data
#   → returns clean JSON ready for engine.py
#
# Usage:
#   from parser.resume_parser import parse_resume
#   result = parse_resume("resume.pdf")
#
# Requirements:
#   pip install pymupdf
#   ANTHROPIC_API_KEY env var set
# ──────────────────────────────────────────────────────────────────────────

import os
import sys
import json
import re

try:
    import fitz  # pymupdf
except ImportError:
    raise ImportError(
        "pymupdf not installed.\n"
        "Run: .venv\\Scripts\\python.exe -m pip install pymupdf"
    )

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.anthropic_client import get_api_key as _get_api_key, call_claude as _call_claude


EXPLICIT_SKILLS = {
    "RAG": r"(?<![A-Za-z0-9])RAG(?![A-Za-z0-9])",
    "Git": r"(?<![A-Za-z0-9])Git(?![A-Za-z0-9])",
    "CI/CD pipelines": r"(?<![A-Za-z0-9])CI\s*[/\-]\s*CD(?![A-Za-z0-9])",
    "FastAPI": r"(?<![A-Za-z0-9])Fast\s*API(?![A-Za-z0-9])",
    "OpenAI API": r"(?<![A-Za-z0-9])OpenAI\s+APIs?(?![A-Za-z0-9])",
    "Python": r"(?<![A-Za-z0-9])Python(?![A-Za-z0-9])",
    "SQL": r"(?<![A-Za-z0-9])SQL(?![A-Za-z0-9])",
    "PostgreSQL": r"(?<![A-Za-z0-9])PostgreSQL|Postgres(?![A-Za-z0-9])",
    "Docker": r"(?<![A-Za-z0-9])Docker(?![A-Za-z0-9])",
    "AWS": r"(?<![A-Za-z0-9])AWS(?![A-Za-z0-9])",
    "Pytest": r"(?<![A-Za-z0-9])Pytest(?![A-Za-z0-9])",
    "React": r"(?<![A-Za-z0-9])React(?:\.js|JS)?(?![A-Za-z0-9])",
    "Embeddings": r"(?<![A-Za-z0-9])Embeddings?(?![A-Za-z0-9])",
}


# ── Internal helpers ───────────────────────────────────────────────────────


def _extract_text_from_pdf(pdf_path):
    """
    Extract all text from a PDF file using pymupdf.
    Handles multi-page PDFs, preserves line breaks.
    Returns raw text string.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    doc  = fitz.open(pdf_path)
    text = ""

    for page_num, page in enumerate(doc):
        page_text = page.get_text("text")
        text += f"\n--- Page {page_num + 1} ---\n"
        text += page_text

    doc.close()

    if not text.strip():
        raise ValueError(
            f"Could not extract text from {pdf_path}.\n"
            "The PDF might be scanned/image-based. "
            "Try a text-based PDF."
        )

    return text.strip()


def _extract_text_from_bytes(pdf_bytes):
    """
    Extract text from PDF bytes (for API file uploads).
    """
    doc  = fitz.open(stream=pdf_bytes, filetype="pdf")
    text = ""
    for page_num, page in enumerate(doc):
        text += f"\n--- Page {page_num + 1} ---\n"
        text += page.get_text("text")
    doc.close()
    return text.strip()


def _parse_claude_json(text):
    """
    Safely parse JSON from Claude response.
    Handles markdown code blocks like ```json ... ```
    """
    # Strip markdown code blocks if present
    text = re.sub(r"```json\s*", "", text)
    text = re.sub(r"```\s*",     "", text)
    text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in the text
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        raise ValueError(
            f"Could not parse Claude response as JSON.\n"
            f"Response was: {text[:200]}..."
        )


def _clean_skills(skills, raw_text):
    """Deduplicate LLM output and recover important terms explicitly in the CV."""
    recovered = list(skills) + [
        skill for skill, pattern in EXPLICIT_SKILLS.items()
        if re.search(pattern, raw_text, re.IGNORECASE)
    ]
    seen = set()
    result = []
    for skill in recovered:
        clean = skill.strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            result.append(clean)
    return result


def _education_level(education):
    """Return the highest explicitly parsed education level."""
    text = " ".join(map(str, education)).lower()
    if re.search(r"\b(phd|ph\.d|doctorate|doctoral)\b", text):
        return "Doctorate"
    if re.search(r"\b(master|masters|msc|m\.sc|mba|mtech|m\.tech|ms|ma|meng)\b", text):
        return "Master's"
    if re.search(r"\b(bachelor|bachelors|bsc|b\.sc|undergraduate|btech|b\.tech|bs|ba|beng)\b", text):
        return "Undergraduate"
    return "Not identified"


# ── Public API ─────────────────────────────────────────────────────────────

def extract_text(pdf_path):
    """
    Public function to extract raw text from a PDF.
    Useful for debugging — see what text Claude receives.
    """
    return _extract_text_from_pdf(pdf_path)


def parse_resume(pdf_path, api_key=None):
    """
    Full resume parser — extracts structured data from a PDF resume.

    Args:
        pdf_path: path to the PDF file e.g. "resume.pdf"
        api_key:  Anthropic API key (or ANTHROPIC_API_KEY env var)

    Returns dict:
    {
        "raw_text_length": int,       number of characters extracted
        "skills": [str, ...],         all skills found in the resume
        "job_titles": [str, ...],     job titles with company + dates
        "education": [str, ...],      degrees with institution + year
        "years_experience": int,      estimated total years of experience
        "seniority_level": str,       "Junior" | "Mid" | "Senior" | "Lead"
        "summary": str,               one sentence profile summary
        "extraction_confidence": str  "high" | "medium" | "low"
    }
    """
    key = _get_api_key(api_key)

    # Step 1: Extract raw text from PDF
    print(f"  📄 Extracting text from {os.path.basename(pdf_path)}...")
    raw_text = _extract_text_from_pdf(pdf_path)
    full_text = raw_text
    print(f"  ✅ Extracted {len(raw_text):,} characters from PDF")

    # Truncate if very long (Claude has context limits)
    # 8000 chars = ~2000 tokens, well within limits
    if len(raw_text) > 8000:
        raw_text = raw_text[:8000] + "\n[... truncated for length ...]"

    # Step 2: Build RAG prompt — inject raw text, ask for structured output
    prompt = f"""You are a professional resume parser. Extract structured information from the resume text below.

RESUME TEXT:
{raw_text}

Extract and return ONLY a valid JSON object with exactly these fields:

{{
  "skills": [
    "list every technical skill, soft skill, tool, technology, framework, methodology mentioned",
    "include: programming languages, software, platforms, certifications, soft skills",
    "examples: Python, SQL, RAG, Git, CI/CD, FastAPI, OpenAI API",
    "return as many skills as you can find — be thorough"
  ],
  "job_titles": [
    "Job Title at Company Name (Start Year - End Year or Present)",
    "example: Data Analyst at HSBC (2022 - Present)",
    "include all positions found"
  ],
  "education": [
    "Degree Name - Institution Name (Year)",
    "example: MSc Data Science - University of Manchester (2024)",
    "include all qualifications found"
  ],
  "years_experience": 0,
  "seniority_level": "Junior or Mid or Senior or Lead",
  "summary": "One sentence describing this person professionally based on their CV",
  "extraction_confidence": "high if CV is clear and detailed, medium if some info missing, low if CV is sparse"
}}

IMPORTANT:
- Return ONLY the JSON object, no other text
- No markdown, no code blocks, no explanation
- If a field has no data, return an empty list [] or 0
- years_experience should be a number (integer)
- Preserve explicitly written tools and acronyms, especially RAG, Git, CI/CD, FastAPI, and OpenAI API
- Do not infer skills that are not present in the resume"""

    # Step 3: Call Claude
    print(f"  🤖 Sending to Claude for extraction...")
    response_text = _call_claude(prompt, key, max_tokens=1000)

    # Step 4: Parse JSON response
    print(f"  🔍 Parsing structured data...")
    parsed = _parse_claude_json(response_text)

    # Step 5: Clean and validate
    result = {
        "raw_text_length":       len(raw_text),
        "skills":                parsed.get("skills", []),
        "job_titles":            parsed.get("job_titles", []),
        "education":             parsed.get("education", []),
        "years_experience":      int(parsed.get("years_experience", 0)),
        "seniority_level":       parsed.get("seniority_level", "Unknown"),
        "summary":               parsed.get("summary", ""),
        "extraction_confidence": parsed.get("extraction_confidence", "medium"),
    }

    result["skills"] = _clean_skills(result["skills"], full_text)
    result["education_level"] = _education_level(result["education"])

    return result


def parse_resume_from_bytes(pdf_bytes, api_key=None):
    """
    Parse a resume from bytes — used by FastAPI file upload endpoint.

    Args:
        pdf_bytes: raw PDF bytes from file upload
        api_key:   Anthropic API key

    Returns same dict as parse_resume()
    """
    key      = _get_api_key(api_key)
    raw_text = _extract_text_from_bytes(pdf_bytes)
    full_text = raw_text

    if len(raw_text) > 8000:
        raw_text = raw_text[:8000] + "\n[... truncated ...]"

    prompt = f"""You are a professional resume parser. Extract structured information from the resume text below.

RESUME TEXT:
{raw_text}

Return ONLY a valid JSON object with exactly these fields:
{{
  "skills": ["all explicitly stated skills, tools, technologies, frameworks, methodologies, and soft skills found; preserve RAG, Git, CI/CD, FastAPI, and OpenAI API"],
  "job_titles": ["Job Title at Company (Year - Year)"],
  "education": ["Degree - Institution (Year)"],
  "years_experience": 0,
  "seniority_level": "Junior or Mid or Senior or Lead",
  "summary": "one sentence professional summary",
  "extraction_confidence": "high or medium or low"
}}

Return ONLY JSON, no other text. Do not infer skills that are not explicitly present."""

    response_text = _call_claude(prompt, key, max_tokens=1000)
    parsed        = _parse_claude_json(response_text)

    result = {
        "raw_text_length":       len(raw_text),
        "skills":                parsed.get("skills", []),
        "job_titles":            parsed.get("job_titles", []),
        "education":             parsed.get("education", []),
        "years_experience":      int(parsed.get("years_experience", 0)),
        "seniority_level":       parsed.get("seniority_level", "Unknown"),
        "summary":               parsed.get("summary", ""),
        "extraction_confidence": parsed.get("extraction_confidence", "medium"),
    }

    result["skills"] = _clean_skills(result["skills"], full_text)
    result["education_level"] = _education_level(result["education"])

    return result


def parse_project_descriptions(text, api_key=None):
    """Extract only skills supported by explicit project evidence."""
    if not text or not text.strip():
        raise ValueError("Project descriptions are required")
    if len(text) > 12000:
        raise ValueError("Project descriptions are too long (12,000 characters max)")

    prompt = f"""Extract technical skills explicitly demonstrated in these project descriptions.

PROJECT DESCRIPTIONS:
{text}

Return ONLY valid JSON in this shape:
{{"evidence": [{{"skill": "RAG", "evidence": "short exact supporting description", "project": "project name if stated"}}]}}

Rules:
- Do not infer a skill from a vague claim.
- Include tools, languages, frameworks, databases, cloud services, testing, deployment, and AI methods.
- Keep evidence under 180 characters.
- Deduplicate skills.
- Return {{"evidence": []}} when nothing is demonstrated."""
    parsed = _parse_claude_json(_call_claude(prompt, _get_api_key(api_key), max_tokens=900))
    evidence, seen = [], set()
    for item in parsed.get("evidence", []):
        skill = str(item.get("skill", "")).strip()
        support = str(item.get("evidence", "")).strip()
        if not skill or not support or skill.lower() in seen:
            continue
        seen.add(skill.lower())
        evidence.append({
            "skill": skill,
            "evidence": support[:180],
            "project": str(item.get("project", "")).strip()[:100],
        })
    recovered_skills = _clean_skills([item["skill"] for item in evidence], text)
    for skill in recovered_skills:
        if skill.lower() not in seen:
            evidence.append({
                "skill": skill,
                "evidence": "Explicitly named in the project description.",
                "project": "",
            })
    return {"skills": [item["skill"] for item in evidence], "evidence": evidence}


def print_resume_result(result):
    """Pretty print parsed resume result."""
    print("\n" + "=" * 60)
    print("  RESUME PARSER RESULTS")
    print("=" * 60)
    print(f"\n  Summary    : {result['summary']}")
    print(f"  Seniority  : {result['seniority_level']}")
    print(f"  Experience : {result['years_experience']} years")
    print(f"  Confidence : {result['extraction_confidence']}")
    print(f"  Text length: {result['raw_text_length']:,} characters")

    print(f"\n  🎯 Skills Found ({len(result['skills'])}):")
    for s in result["skills"]:
        print(f"    - {s}")

    print(f"\n  💼 Job Titles ({len(result['job_titles'])}):")
    for j in result["job_titles"]:
        print(f"    - {j}")

    print(f"\n  🎓 Education ({len(result['education'])}):")
    for e in result["education"]:
        print(f"    - {e}")
    print()


# ── Run directly for testing ───────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    try:
        api_key = _get_api_key()
    except ValueError as e:
        print(f"\n{e}")
        exit(1)

    # Check if PDF path provided as argument
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
    else:
        # Create a sample resume PDF for testing
        print("No PDF provided. Creating a sample resume for testing...")

        sample_pdf_path = "sample_resume.pdf"

        # Create sample PDF using pymupdf
        doc  = fitz.open()
        page = doc.new_page()
        sample_text = """
ROSHNI SHARMA
Data Analyst | roshni@email.com | London, UK

PROFESSIONAL SUMMARY
Data analyst with 3 years experience in business intelligence and data visualisation.

SKILLS
Technical: Python, SQL, Excel, Tableau, Power BI, Pandas, NumPy
Soft Skills: Critical Thinking, Problem Solving, Communication, Team Leadership
Methodologies: Agile, Data Modelling, Statistical Analysis, Machine Learning basics

WORK EXPERIENCE
Data Analyst - HSBC Bank (2022 - Present)
- Analysed customer data using Python and SQL
- Built dashboards in Tableau for senior management
- Collaborated with cross-functional teams

Junior Data Analyst - TechStartup Ltd (2021 - 2022)  
- Supported senior analysts with data cleaning
- Created weekly reports in Excel
- Presented findings to stakeholders

EDUCATION
MSc Data Science - University of Manchester (2021)
BSc Computer Science - University of Leeds (2019)

CERTIFICATIONS
Google Data Analytics Certificate (2022)
Microsoft Excel Expert (2021)
"""
        page.insert_text((50, 50), sample_text, fontsize=10)
        doc.save(sample_pdf_path)
        doc.close()
        print(f"  ✅ Sample resume created: {sample_pdf_path}")
        pdf_path = sample_pdf_path

    print(f"\nParsing: {pdf_path}")
    print("-" * 60)

    result = parse_resume(pdf_path, api_key=api_key)
    print_resume_result(result)

    print("✅ Resume parser working correctly!")
