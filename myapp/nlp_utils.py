import os
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from django.utils import timezone
from rapidfuzz import fuzz

try:
    import spacy
except ImportError:
    spacy = None

try:
    from pypdf import PdfReader
except ImportError:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        PdfReader = None

_NLP_MODEL = None

KNOWN_SKILLS = [
    "Python", "Django", "Flask", "FastAPI", "JavaScript", "TypeScript", "React",
    "Angular", "Vue", "Node.js", "Express", "Next.js", "HTML", "CSS", "Bootstrap",
    "Tailwind CSS", "SQL", "MySQL", "PostgreSQL", "SQLite", "MongoDB", "Redis",
    "Java", "Spring Boot", "C", "C++", "C#", ".NET", "PHP", "Laravel", "Ruby",
    "Ruby on Rails", "Go", "Rust", "Kotlin", "Swift", "Flutter", "React Native",
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Git", "GitHub", "Linux",
    "REST API", "GraphQL", "Machine Learning", "Deep Learning", "NLP", "spaCy",
    "NLTK", "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy",
    "Data Analysis", "Data Science", "Power BI", "Tableau", "Excel", "Figma",
    "UI/UX", "Photoshop", "Agile", "Scrum", "DevOps", "CI/CD", "Jenkins",
    "Cybersecurity", "Networking", "Cloud Computing", "Microservices",
    "Communication", "Leadership", "Project Management", "Problem Solving",
    "Teamwork", "Time Management", "Testing", "Selenium", "Pytest", "JUnit",
]

DEGREE_PATTERNS = [
    (4, "Ph.D / Doctorate", [r"\bph\.?d\b", r"\bdoctorate\b", r"\bdoctoral\b"]),
    (3, "Master's (M.Tech / MCA / MBA / M.Sc)", [
        r"\bm\.?\s*tech\b", r"\bm\.?\s*e\b", r"\bmca\b", r"\bmba\b",
        r"\bm\.?\s*sc\b", r"\bm\.?\s*a\b", r"\bmaster(?:'s)?\b", r"\bpost\s*graduate\b",
    ]),
    (2, "Bachelor's (B.Tech / B.E / BCA / B.Sc)", [
        r"\bb\.?\s*tech\b", r"\bb\.?\s*e\b", r"\bbca\b", r"\bb\.?\s*sc\b",
        r"\bb\.?\s*com\b", r"\bb\.?\s*a\b", r"\bbachelor(?:'s)?\b", r"\bb\.?\s*eng\b",
        r"\bundergraduate\b", r"\bgraduate\b",
    ]),
    (1, "Diploma / High School", [r"\bdiploma\b", r"\bpolytechnic\b", r"\b12th\b", r"\bhsc\b", r"\bhigh\s*school\b"]),
]


def get_nlp():
    """Lazy-load and cache the spaCy English model."""
    global _NLP_MODEL
    if _NLP_MODEL is None and spacy is not None:
        try:
            _NLP_MODEL = spacy.load("en_core_web_md")
        except Exception:
            try:
                _NLP_MODEL = spacy.blank("en")
            except Exception:
                _NLP_MODEL = False
    return _NLP_MODEL if _NLP_MODEL else None


def extract_text_from_file(file_path):
    """Extract plain text from PDF, DOCX, or TXT CV files."""
    if not file_path or not os.path.exists(file_path):
        return ""

    ext = os.path.splitext(file_path)[1].lower()
    text_parts = []

    if ext == ".pdf" and PdfReader is not None:
        try:
            reader = PdfReader(file_path)
            for page in reader.pages:
                page_text = page.extract_text() or ""
                if page_text:
                    text_parts.append(page_text)
        except Exception:
            pass
    elif ext == ".docx":
        try:
            with zipfile.ZipFile(file_path) as zf:
                if "word/document.xml" in zf.namelist():
                    xml_content = zf.read("word/document.xml")
                    tree = ET.fromstring(xml_content)
                    for elem in tree.iter():
                        if elem.tag.endswith("}t") and elem.text:
                            text_parts.append(elem.text)
                        elif elem.tag.endswith("}p"):
                            text_parts.append("\n")
        except Exception:
            pass
    else:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text_parts.append(f.read())
        except Exception:
            pass

    return "\n".join(text_parts).strip()


def _extract_email(text):
    match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else ""


def _extract_phone(text):
    match = re.search(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4,5}", text)
    if match:
        digits = re.sub(r"\D", "", match.group(0))
        if 10 <= len(digits) <= 13:
            return match.group(0).strip()
    return ""


def _extract_name(text, nlp):
    # Check first few lines for a clean name header
    lines = [line.strip() for line in text.splitlines() if line.strip()][:6]
    for line in lines:
        if "@" in line or any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
            lowered = line.lower()
            if lowered not in {"resume", "curriculum vitae", "cv", "profile", "summary", "contact"}:
                return line

    if nlp is not None:
        doc = nlp(text[:600])
        for ent in doc.ents:
            if ent.label_ == "PERSON" and 1 <= len(ent.text.split()) <= 4:
                return ent.text.strip()
    return ""


def _skill_in_text(skill, text_lower, text_tokens):
    skill_lower = skill.lower().strip()
    if not skill_lower:
        return False

    # Direct boundary match (safe for C++, C#, .NET, Node.js)
    escaped = re.escape(skill_lower)
    if re.search(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", text_lower):
        return True

    # Fuzzy check against tokens/phrases for slight variations (e.g., ReactJS -> React)
    for token in text_tokens:
        if len(token) >= 2 and fuzz.ratio(skill_lower, token) >= 88:
            return True
    return False


def _extract_skills(text, extra_skills=None):
    text_lower = text.lower()
    raw_tokens = re.split(r"[,;\n•|/()]+", text_lower)
    text_tokens = [t.strip() for t in raw_tokens if 1 < len(t.strip()) <= 40]

    candidates = list(KNOWN_SKILLS)
    if extra_skills:
        for s in extra_skills:
            if s.strip() and s.strip().lower() not in {c.lower() for c in candidates}:
                candidates.append(s.strip())

    found = []
    seen = set()
    for skill in candidates:
        if _skill_in_text(skill, text_lower, text_tokens):
            key = skill.lower()
            if key not in seen:
                seen.add(key)
                found.append(skill)
    return found


def _extract_qualification(text):
    text_lower = text.lower()
    matched_labels = []
    highest_level = 0

    for level, label, patterns in DEGREE_PATTERNS:
        for pat in patterns:
            if re.search(pat, text_lower):
                if level > highest_level:
                    highest_level = level
                if label not in matched_labels:
                    matched_labels.append(label)
                break

    if matched_labels:
        return matched_labels[0], highest_level
    return "Not Specified", 0


def _extract_experience(text):
    text_lower = text.lower()

    # Pattern 1: explicit "X years" / "X+ yrs"
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s*(?:experience|exp)?", text_lower)
    if matches:
        years = max(float(m) for m in matches if float(m) <= 45)
        label = f"{int(years) if years.is_integer() else years} years"
        return label, years

    # Pattern 2: "X months"
    month_matches = re.findall(r"(\d+)\s*\+?\s*months?(?:\s+of)?\s*(?:experience|exp|internship)?", text_lower)
    if month_matches:
        months = max(int(m) for m in month_matches if int(m) <= 60)
        years = round(months / 12.0, 1)
        return f"{months} months ({years} yrs)", years

    # Pattern 3: Year ranges like 2021 - 2024 or 2022 - Present
    current_year = datetime.now().year
    ranges = re.findall(r"\b(20\d{2}|19\d{2})\s*[-–to]+\s*(20\d{2}|19\d{2}|present|current)\b", text_lower)
    total_years = 0.0
    for start_str, end_str in ranges:
        start_y = int(start_str)
        end_y = current_year if end_str in ("present", "current") else int(end_str)
        if 1980 <= start_y <= end_y <= current_year + 1:
            total_years += (end_y - start_y)
    if total_years > 0:
        total_years = min(total_years, 40.0)
        return f"{int(total_years) if total_years.is_integer() else total_years} years", float(total_years)

    if "fresher" in text_lower or "entry level" in text_lower:
        return "Fresher (0 years)", 0.0

    return "0 years / Not Specified", 0.0


def extract_cv_details(text, job_skills=None):
    """Run NLP + regex pipeline to extract structured candidate details from CV text."""
    nlp = get_nlp()
    name = _extract_name(text, nlp)
    email = _extract_email(text)
    phone = _extract_phone(text)
    skills = _extract_skills(text, extra_skills=job_skills)
    qualification, qual_level = _extract_qualification(text)
    experience_str, experience_years = _extract_experience(text)

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "skills": skills,
        "qualification": qualification,
        "qualification_level": qual_level,
        "experience": experience_str,
        "experience_years": experience_years,
        "raw_text": text,
    }


def _parse_required_experience_years(exp_str):
    if not exp_str:
        return 0.0
    lower = exp_str.lower()
    if "fresher" in lower or "entry" in lower:
        return 0.0
    nums = re.findall(r"\d+(?:\.\d+)?", lower)
    if nums:
        return float(nums[0])
    return 0.0


def _parse_required_qualification_level(qual_str):
    if not qual_str:
        return 0
    lower = qual_str.lower()
    if "any" in lower:
        return 0
    for level, _, patterns in DEGREE_PATTERNS:
        for pat in patterns:
            if re.search(pat, lower):
                return level
    return 2  # Default to Bachelor's level if specific degree text is given


def calculate_job_match(cv_details, job):
    """Calculate job requirement match percentage and skill gap analysis."""
    required_skills = job.get_skills_list()
    candidate_skills = cv_details.get("skills", [])
    candidate_skills_lower = [s.lower() for s in candidate_skills]
    raw_text_lower = (cv_details.get("raw_text") or "").lower()

    matched_skills = []
    missing_skills = []

    for req in required_skills:
        req_lower = req.lower()
        found = False
        if req_lower in candidate_skills_lower:
            found = True
        elif re.search(rf"(?<![a-z0-9]){re.escape(req_lower)}(?![a-z0-9])", raw_text_lower):
            found = True
        else:
            for cs in candidate_skills_lower:
                if fuzz.token_set_ratio(req_lower, cs) >= 85:
                    found = True
                    break

        if found:
            matched_skills.append(req)
        else:
            missing_skills.append(req)

    # 1. Skills score (60%)
    if required_skills:
        skills_score = (len(matched_skills) / len(required_skills)) * 100.0
    else:
        skills_score = 100.0

    # 2. Qualification score (20%)
    req_qual_level = _parse_required_qualification_level(job.qualification)
    cand_qual_level = cv_details.get("qualification_level", 0)
    if req_qual_level == 0:
        qual_score = 100.0
    elif cand_qual_level >= req_qual_level:
        qual_score = 100.0
    elif cand_qual_level > 0:
        qual_score = 50.0
    else:
        qual_score = 20.0

    # 3. Experience score (20%)
    req_exp_years = _parse_required_experience_years(job.experience)
    cand_exp_years = cv_details.get("experience_years", 0.0) or 0.0
    if req_exp_years <= 0:
        exp_score = 100.0
    elif cand_exp_years >= req_exp_years:
        exp_score = 100.0
    elif cand_exp_years > 0:
        exp_score = round((cand_exp_years / req_exp_years) * 100.0, 1)
    else:
        exp_score = 20.0

    total_match = round((0.60 * skills_score) + (0.20 * qual_score) + (0.20 * exp_score), 1)

    return {
        "match_percentage": total_match,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "match_details": {
            "skills_score": round(skills_score, 1),
            "qualification_score": round(qual_score, 1),
            "experience_score": round(exp_score, 1),
            "matched_count": len(matched_skills),
            "required_count": len(required_skills),
        },
    }


def analyze_application_cv(application):
    """Extract CV details using NLP and compute match score & skill gap for an Application."""
    file_path = None
    if application.resume and hasattr(application.resume, "path") and os.path.exists(application.resume.path):
        file_path = application.resume.path
    elif application.student.resume and hasattr(application.student.resume, "path") and os.path.exists(application.student.resume.path):
        file_path = application.student.resume.path

    text = extract_text_from_file(file_path) if file_path else ""
    job_skills = application.job.get_skills_list()
    cv_details = extract_cv_details(text, job_skills=job_skills)
    match_result = calculate_job_match(cv_details, application.job)

    application.extracted_name = cv_details["name"] or application.name or application.student.full_name
    application.extracted_email = cv_details["email"] or application.email or application.student.email
    application.extracted_phone = cv_details["phone"] or application.phone or application.student.phone
    application.extracted_skills = ", ".join(cv_details["skills"])
    application.extracted_qualification = cv_details["qualification"]
    application.extracted_experience = cv_details["experience"]
    application.extracted_experience_years = cv_details["experience_years"]
    application.extracted_text = text[:4000]
    application.match_percentage = match_result["match_percentage"]
    application.matched_skills = ", ".join(match_result["matched_skills"])
    application.missing_skills = ", ".join(match_result["missing_skills"])
    application.match_details = match_result["match_details"]
    application.cv_extracted_at = timezone.now()
    application.save()
    return application


def get_student_skills(student):
    """Collect normalized unique skills from student's profile, CV, and analyzed applications."""
    skills = []
    seen = set()

    def _add(skill_list):
        for s in skill_list:
            clean = s.strip()
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                skills.append(clean)

    if getattr(student, "skills", ""):
        _add(student.skills.split(","))

    # Include skills already extracted from any previous application
    for app in student.applications.exclude(extracted_skills=""):
        _add(app.get_extracted_skills_list())

    # If still empty and student has an uploaded resume, extract from it
    if not skills and student.resume and hasattr(student.resume, "path") and os.path.exists(student.resume.path):
        text = extract_text_from_file(student.resume.path)
        if text:
            _add(_extract_skills(text))

    return skills


def recommend_jobs_for_student(student, jobs_qs, limit=4):
    """Return jobs ranked by skill overlap with the student's skills."""
    student_skills = get_student_skills(student)
    if not student_skills:
        return []

    student_skills_lower = [s.lower() for s in student_skills]
    recommendations = []

    for job in jobs_qs:
        req_skills = job.get_skills_list()
        if not req_skills:
            continue

        matched = []
        missing = []
        for req in req_skills:
            req_lower = req.lower()
            is_match = req_lower in student_skills_lower or any(
                fuzz.token_set_ratio(req_lower, cs) >= 85 for cs in student_skills_lower
            )
            if is_match:
                matched.append(req)
            else:
                missing.append(req)

        if matched:
            score = round((len(matched) / len(req_skills)) * 100.0, 1)
            recommendations.append({
                "job": job,
                "score": score,
                "matched_skills": matched,
                "missing_skills": missing,
            })

    recommendations.sort(key=lambda item: (item["score"], len(item["matched_skills"])), reverse=True)
    return recommendations[:limit]
