# Smart Resume Screener (TalentMatch)

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![LLM Engine: Gemini 3.6 Flash](https://img.shields.io/badge/LLM-Gemini%203.6%20Flash-purple.svg)](https://ai.google.dev/)
[![Storage: SQLite](https://img.shields.io/badge/Database-SQLite-blue.svg)](https://www.sqlite.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> An intelligent, full-stack resume screening platform that parses PDF & text resumes, extracts structured candidate profiles, and computes semantic match scores against job descriptions using Google's **Gemini 3.6 Flash LLM**.

---

## 📋 Requirements Compliance Matrix

This repository satisfies all requirements outlined in the project specification:

| Specification Requirement | Implementation Details | Status |
| :--- | :--- | :---: |
| **Input: PDF/Text Resumes + Job Description** | Supports multi-page PDF uploads via `pypdf` + raw text paste + job description textarea | ✅ **Complete** |
| **Structured Entity Extraction** | Extracts `skills`, `experience_years`, `education`, `email`, `phone`, and candidate `name` | ✅ **Complete** |
| **LLM Semantic Scoring** | Computes candidate fit (0–100) using **Gemini 3.6 Flash** with JSON Schema enforcement | ✅ **Complete** |
| **Shortlisted Candidate Display** | Visual ranked shortlist with match scores, narrative justifications, strengths, and gaps | ✅ **Complete** |
| **Interactive Resume Review** | Clicking **"Needs Review"** (or any candidate badge) opens modal dialog with parsed resume text | ✅ **Complete** |
| **Backend API** | Pure Python WSGI application (`app.py`), zero framework overhead | ✅ **Complete** |
| **Frontend Dashboard** | Modern responsive web interface with glassmorphic modal and live AI status indicators | ✅ **Complete** |
| **Database Storage** | Persistent SQLite database at `data/candidates.db` | ✅ **Complete** |
| **Database Management** | One-click option to clear database records with confirmation safeguards | ✅ **Complete** |

---

## 🏗️ System Architecture

```
                                  ┌─────────────────────────────┐
                                  │      User Interface         │
                                  │ (HTML5 / Vanilla JS / CSS3) │
                                  └──────────────┬──────────────┘
                                                 │
                                                 ▼
                                  ┌─────────────────────────────┐
                                  │   Python WSGI Server API    │
                                  │          (app.py)           │
                                  └──────┬──────────────┬───────┘
                                         │              │
                    ┌────────────────────┘              └────────────────────┐
                    ▼                                                        ▼
┌────────────────────────────────────────┐                ┌────────────────────────────────────┐
│      Entity Extraction & Ingestion     │                │       SQLite Database Storage       │
│  - PDF Text Extraction (pypdf)         │                │        (data/candidates.db)        │
│  - Skill, Exp & Education Parsers      │                └────────────────────────────────────┘
└───────────────────┬────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│                              LLM Semantic Matching Engine                                    │
│  - Primary: Google Gemini 3.6 Flash REST API (JSON Schema Enforcement)                        │
│  - Fallback: Local Weighted Heuristic Engine (70% Skills, 20% Exp, 10% Edu)                   │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 🤖 LLM Prompt & Schema Engineering

The application uses Google's **Gemini 3.6 Flash** REST API (`https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent`) with `responseMimeType: "application/json"` and strict `responseSchema` validation to guarantee structured, deterministic outputs without format hallucinations.

### 1. System & User Prompt Template
```text
You are an expert HR recruiter and talent evaluator. Analyze this candidate resume against the given job description.

JOB DESCRIPTION:
{job_description}

CANDIDATE PROFILE:
Name: {candidate_name}
Experience: {experience_years} years
Education: {education}
Detected Skills: {skills_list}

FULL RESUME TEXT:
{resume_text}

Evaluate candidate fit objectively. Provide an overall fit score (0-100), concise narrative evaluation, specific strengths, gaps/deficits, actionable recommendation, and decision ("Strong match", "Potential fit", or "Needs review").
```

### 2. Enforced JSON Schema (`responseSchema`)
```json
{
  "type": "OBJECT",
  "properties": {
    "score": { "type": "INTEGER" },
    "justification": { "type": "STRING" },
    "strengths": { "type": "ARRAY", "items": { "type": "STRING" } },
    "gaps": { "type": "ARRAY", "items": { "type": "STRING" } },
    "recommendation": { "type": "STRING" },
    "decision": { "type": "STRING" }
  },
  "required": ["score", "justification", "strengths", "gaps", "recommendation", "decision"]
}
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Git

### 1. Clone & Setup Repository
```bash
git clone https://github.com/idfcLeo/SmartResumeScanner.git
cd SmartResumeScanner
python -m pip install -r requirements.txt
```

### 2. Configure Gemini API Key (Optional but Recommended)
Create a `.env` file in the project root:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```
> *Note: `.env` is git-ignored to prevent key leaks. If no API key is provided, the system automatically falls back to the built-in local heuristic match engine.*

### 3. Launch Server
```bash
python app.py
```
Open **[http://localhost:8000](http://localhost:8000)** in your browser.

---

## 📡 API Reference

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `GET /api/status` | `GET` | Returns AI connection status (`ai_enabled: true/false`) and active model info. |
| `GET /api/candidates` | `GET` | Retrieves all parsed candidate profiles stored in SQLite. |
| `POST /api/candidates` | `POST` | Parses and stores candidate profile from JSON text payload. |
| `POST /api/upload` | `POST` | Ingests and parses `.pdf` or `.txt` resume files (`multipart/form-data`). |
| `POST /api/match` | `POST` | Ranks candidates against a job description using **Gemini 3.6 Flash LLM**. |
| `POST /api/candidates/clear` | `POST` / `DELETE` | Clears all candidate records from the SQLite database. |

---

## 🎥 Demo Video

[![Watch Smart Resume Screener Demo Video](https://img.youtube.com/vi/oGaRCwoH2eA/maxresdefault.jpg)](https://youtu.be/oGaRCwoH2eA)

> 📺 **Watch the 2-Minute Walkthrough Video**: [https://youtu.be/oGaRCwoH2eA](https://youtu.be/oGaRCwoH2eA)

---

## 📝 License

Distributed under the MIT License. See `LICENSE` for details.

