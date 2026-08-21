"""Smart Resume Screener - dependency-light local web application."""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import urllib.request
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server

BASE_DIR = Path(__file__).parent
# Some managed Python installations omit the per-user site-packages directory.
# Load the project-local dependency bundle first so `python app.py` remains reliable.
PACKAGE_DIR = BASE_DIR / "packages"
if PACKAGE_DIR.exists():
    sys.path.insert(0, str(PACKAGE_DIR))

try:
    from pypdf import PdfReader
except ImportError:  # A useful error is returned when a PDF is uploaded.
    PdfReader = None

UPLOAD_DIR = BASE_DIR / "data" / "uploads"
DB_PATH = BASE_DIR / "data" / "candidates.db"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

SKILL_LIBRARY = {
    "Python", "Java", "JavaScript", "TypeScript", "React", "Node.js", "SQL", "PostgreSQL",
    "MySQL", "MongoDB", "AWS", "Azure", "Docker", "Kubernetes", "Git", "Linux", "HTML",
    "CSS", "Flask", "Django", "FastAPI", "Pandas", "NumPy", "TensorFlow", "PyTorch",
    "Machine Learning", "Data Analysis", "Power BI", "Tableau", "Excel", "Figma", "Agile",
    "REST API", "GraphQL", "CI/CD", "Jenkins", "Terraform", "C++", "C#", "Spring Boot",
}


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS candidates (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT, phone TEXT,
            resume_text TEXT NOT NULL, skills TEXT NOT NULL, experience_years REAL,
            education TEXT, source_filename TEXT, created_at TEXT NOT NULL
        )""")


# Gunicorn imports this module instead of running the local `__main__` block,
# so initialize storage at import time for both local and deployed servers.
init_db()


def json_response(start_response, status, payload):
    body = json.dumps(payload).encode("utf-8")
    start_response(status, [("Content-Type", "application/json; charset=utf-8"),
                            ("Content-Length", str(len(body))), ("Access-Control-Allow-Origin", "*")])
    return [body]


def extract_skills(text: str):
    found = []
    normalized = text.lower()
    for skill in SKILL_LIBRARY:
        # A period is a common sentence delimiter, so it must not suppress a
        # match such as "React.". Literal periods within a skill (Node.js)
        # are still matched by the escaped skill name itself.
        pattern = r"(?<![A-Za-z0-9+#])" + re.escape(skill.lower()) + r"(?![A-Za-z0-9+#])"
        if re.search(pattern, normalized):
            found.append(skill)
    return sorted(found, key=str.lower)


def parse_resume(text: str):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    email = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone = re.search(r"(?:\+?\d[\d .()\-]{8,}\d)", text)
    name = lines[0] if lines else "Unnamed candidate"
    if len(name) > 80 or "@" in name or re.search(r"resume|curriculum vitae", name, re.I):
        name = "Unnamed candidate"
    years = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)", text, re.I)]
    education_terms = re.findall(r"(?:B\.?(?:Tech|E|Sc|A)\b|M\.?(?:Tech|S|BA)\b|Bachelor(?:'s)?|Master(?:'s)?|Ph\.?D)[^\n,;]*", text, re.I)
    return {
        "name": name.title() if name.isupper() else name,
        "email": email.group(0) if email else "",
        "phone": phone.group(0) if phone else "",
        "skills": extract_skills(text),
        "experience_years": max(years) if years else 0,
        "education": education_terms[0].strip() if education_terms else "Not detected",
    }


import os

def get_gemini_api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        env_file = BASE_DIR / ".env"
        if env_file.exists():
            try:
                for line in env_file.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line.startswith("GEMINI_API_KEY="):
                        key = line.split("=", 1)[1].strip().strip('"').strip("'")
                        break
            except Exception:
                pass
    return key


def call_gemini_ai_scoring(candidate: dict, job_description: str) -> dict | None:
    api_key = get_gemini_api_key()
    if not api_key:
        return None
        
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={api_key}"
    
    prompt = f"""You are an expert HR recruiter and talent evaluator. Analyze this candidate resume against the given job description.

JOB DESCRIPTION:
{job_description}

CANDIDATE PROFILE:
Name: {candidate.get('name', 'Candidate')}
Experience: {candidate.get('experience_years', 0)} years
Education: {candidate.get('education', 'Not detected')}
Detected Skills: {', '.join(candidate.get('skills', []))}

FULL RESUME TEXT:
{candidate.get('resume_text', '')[:3500]}

Evaluate candidate fit objectively. Provide an overall fit score (0-100), concise narrative evaluation, specific strengths, gaps/deficits, actionable recommendation, and decision ("Strong match", "Potential fit", or "Needs review")."""

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "score": {"type": "INTEGER"},
                    "justification": {"type": "STRING"},
                    "strengths": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "gaps": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "recommendation": {"type": "STRING"},
                    "decision": {"type": "STRING"}
                },
                "required": ["score", "justification", "strengths", "gaps", "recommendation", "decision"]
            }
        }
    }
    
    try:
        req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=15) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            raw_text = res_data['candidates'][0]['content']['parts'][0]['text']
            return json.loads(raw_text)
    except Exception as exc:
        print(f"Gemini API Notice: {exc}")
        return None


def score_candidate(candidate, job_description: str):
    required = extract_skills(job_description)
    candidate_skills = set(candidate.get("skills", []))
    matched = [skill for skill in required if skill in candidate_skills]
    missing = [skill for skill in required if skill not in candidate_skills]
    
    skill_score = (len(matched) / len(required) * 70) if required else 35
    requested_years = re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)", job_description, re.I)
    target_years = max(map(float, requested_years)) if requested_years else 0
    experience_score = 20 if not target_years else min(20, candidate.get("experience_years", 0) / target_years * 20)
    education_score = 10 if candidate.get("education") != "Not detected" else 3
    local_score = round(min(100, skill_score + experience_score + education_score))

    # Try Gemini AI Analysis
    ai_res = call_gemini_ai_scoring(candidate, job_description)
    if ai_res:
        score = max(0, min(100, int(ai_res.get("score", local_score))))
        decision = ai_res.get("decision") or ("Strong match" if score >= 70 else ("Potential fit" if score >= 45 else "Needs review"))
        return {
            "score": score,
            "matched_skills": matched,
            "missing_skills": missing,
            "justification": ai_res.get("justification", ""),
            "strengths": ai_res.get("strengths", []),
            "gaps": ai_res.get("gaps", []),
            "recommendation": ai_res.get("recommendation", ""),
            "decision": decision,
            "skill_score": round(skill_score),
            "experience_score": round(experience_score),
            "education_score": round(education_score),
            "target_years": target_years,
            "ai_powered": True,
            "model_name": "Gemini 3.6 Flash"
        }

    # Local deterministic fallback
    skill_desc = f"Matched {len(matched)} of {len(required)} job skills ({', '.join(matched) if matched else 'None'})." if required else f"Found {len(candidate_skills)} skills on candidate resume."
    if missing:
        skill_desc += f" Missing key required skills: {', '.join(missing)}."
    exp_desc = f" Has {candidate.get('experience_years', 0):g} years experience" + (f" against a role requirement of {target_years:g}+ years." if target_years else ".")
    edu_desc = f" Education: {candidate.get('education', 'Not detected')}."
    justification = f"{skill_desc}{exp_desc}{edu_desc}"
    
    strengths = []
    if matched: strengths.append(f"Matched {len(matched)} required skill(s): {', '.join(matched)}")
    if candidate.get("experience_years", 0) > 0: strengths.append(f"{candidate['experience_years']:g} years of experience detected")
    if candidate.get("education") != "Not detected": strengths.append(f"Education credential: {candidate['education']}")
    
    gaps = []
    if missing: gaps.append(f"Missing {len(missing)} required skill(s): {', '.join(missing)}")
    if target_years and candidate.get("experience_years", 0) < target_years:
        gaps.append(f"Experience ({candidate.get('experience_years', 0):g} yrs) is below requested target of {target_years:g} yrs")

    decision = "Strong match" if local_score >= 70 else ("Potential fit" if local_score >= 45 else "Needs review")
    recommendation = "Strong Candidate — High qualification alignment." if local_score >= 70 else ("Potential Fit — Moderate alignment." if local_score >= 45 else "Needs Review — Candidate has noticeable skill or experience gaps.")

    return {
        "score": local_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "justification": justification,
        "strengths": strengths,
        "gaps": gaps,
        "recommendation": recommendation,
        "decision": decision,
        "skill_score": round(skill_score),
        "experience_score": round(experience_score),
        "education_score": round(education_score),
        "target_years": target_years,
        "ai_powered": False
    }


def candidate_dict(row):
    return {**dict(row), "skills": json.loads(row["skills"]), "experience_years": row["experience_years"] or 0}


def read_uploaded_resume(environ):
    """Read the `resume` form field without the removed `cgi` module.

    The browser sends a normal multipart/form-data request. This intentionally
    small parser handles that single file field and keeps the app dependency
    light on Python 3.13+.
    """
    content_type = environ.get("CONTENT_TYPE", "")
    boundary_match = re.search(r"boundary=(?:\"([^\"]+)\"|([^;\s]+))", content_type)
    if not boundary_match:
        raise ValueError("Invalid upload request: missing multipart boundary.")
    boundary = (boundary_match.group(1) or boundary_match.group(2)).encode("utf-8")
    size = int(environ.get("CONTENT_LENGTH", "0"))
    raw_body = environ["wsgi.input"].read(size)
    for part in raw_body.split(b"--" + boundary):
        if b"\r\n\r\n" not in part:
            continue
        headers, content = part.split(b"\r\n\r\n", 1)
        disposition = re.search(br'Content-Disposition:.*?name="([^"]+)"(?:;\s*filename="([^"]*)")?', headers, re.I)
        if not disposition or disposition.group(1) != b"resume":
            continue
        filename = Path((disposition.group(2) or b"resume.txt").decode("utf-8", errors="replace")).name
        return content.rstrip(b"\r\n"), filename
    raise ValueError("Choose a resume file.")


def application(environ, start_response):
    method, path = environ["REQUEST_METHOD"], environ["PATH_INFO"]
    if method == "OPTIONS":
        return json_response(start_response, "204 No Content", {})
    if path == "/":
        content = (BASE_DIR / "static" / "index.html").read_bytes()
        start_response("200 OK", [("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(content)))])
        return [content]
    if path == "/static/app.js":
        content = (BASE_DIR / "static" / "app.js").read_bytes()
        start_response("200 OK", [("Content-Type", "application/javascript; charset=utf-8"), ("Content-Length", str(len(content)))])
        return [content]
    if path == "/static/styles.css":
        content = (BASE_DIR / "static" / "styles.css").read_bytes()
        start_response("200 OK", [("Content-Type", "text/css; charset=utf-8"), ("Content-Length", str(len(content)))])
        return [content]
    if path == "/api/status" and method == "GET":
        has_key = bool(get_gemini_api_key())
        return json_response(start_response, "200 OK", {
            "ai_enabled": has_key,
            "ai_model": "Gemini 3.6 Flash" if has_key else "Local Heuristic Engine"
        })
    if path == "/api/candidates" and method == "GET":
        with db() as conn:
            rows = conn.execute("SELECT * FROM candidates ORDER BY created_at DESC").fetchall()
        return json_response(start_response, "200 OK", {"candidates": [candidate_dict(row) for row in rows]})
    if (path == "/api/candidates/clear" and method in ("POST", "DELETE")) or (path == "/api/candidates" and method == "DELETE"):
        with db() as conn:
            conn.execute("DELETE FROM candidates")
        return json_response(start_response, "200 OK", {"message": "All candidate records deleted from database."})
    if path == "/api/candidates" and method == "POST":
        try:
            size = int(environ.get("CONTENT_LENGTH", "0"))
            body = json.loads(environ["wsgi.input"].read(size) or b"{}")
            text = body.get("resume_text", "").strip()
            if not text:
                return json_response(start_response, "400 Bad Request", {"error": "Resume text is required."})
            parsed = parse_resume(text)
            parsed["name"] = body.get("name", "").strip() or parsed["name"]
            parsed["id"] = str(uuid.uuid4())
            parsed["resume_text"] = text
            parsed["source_filename"] = "Pasted text"
            parsed["created_at"] = datetime.now(timezone.utc).isoformat()
            with db() as conn:
                conn.execute("INSERT INTO candidates VALUES (:id,:name,:email,:phone,:resume_text,:skills,:experience_years,:education,:source_filename,:created_at)",
                             {**parsed, "skills": json.dumps(parsed["skills"])})
            return json_response(start_response, "201 Created", {"candidate": parsed})
        except json.JSONDecodeError:
            return json_response(start_response, "400 Bad Request", {"error": "Invalid JSON."})
    if path == "/api/upload" and method == "POST":
        try:
            data, filename = read_uploaded_resume(environ)
            if filename.lower().endswith(".pdf"):
                if not PdfReader: raise ValueError("PDF support is unavailable. Install pypdf.")
                text = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(data)).pages)
            else:
                text = data.decode("utf-8", errors="replace")
            if not text.strip(): raise ValueError("No readable text was found in this file.")
            parsed = parse_resume(text)
            parsed.update(id=str(uuid.uuid4()), resume_text=text, source_filename=filename, created_at=datetime.now(timezone.utc).isoformat())
            with db() as conn:
                conn.execute("INSERT INTO candidates VALUES (:id,:name,:email,:phone,:resume_text,:skills,:experience_years,:education,:source_filename,:created_at)", {**parsed, "skills": json.dumps(parsed["skills"])})
            return json_response(start_response, "201 Created", {"candidate": parsed})
        except Exception as exc:
            return json_response(start_response, "400 Bad Request", {"error": str(exc)})
    if path == "/api/match" and method == "POST":
        size = int(environ.get("CONTENT_LENGTH", "0")); body = json.loads(environ["wsgi.input"].read(size) or b"{}")
        job = body.get("job_description", "").strip()
        if not job: return json_response(start_response, "400 Bad Request", {"error": "Job description is required."})
        with db() as conn: rows = conn.execute("SELECT * FROM candidates").fetchall()
        results = []
        for row in rows:
            candidate = candidate_dict(row); results.append({"candidate": candidate, **score_candidate(candidate, job)})
        results.sort(key=lambda item: item["score"], reverse=True)
        return json_response(start_response, "200 OK", {"job_skills": extract_skills(job), "matches": results})
    return json_response(start_response, "404 Not Found", {"error": "Not found"})


class LocalServer(ThreadingMixIn, WSGIServer):
    """Keep requests responsive while rejecting duplicate app instances."""
    allow_reuse_address = False
    daemon_threads = True


if __name__ == "__main__":
    print("Smart Resume Screener running at http://localhost:8000")
    make_server("127.0.0.1", 8000, application, server_class=LocalServer).serve_forever()
