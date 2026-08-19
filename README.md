# Smart Resume Screener (TalentMatch)

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Architecture: WSGI + SQLite](https://img.shields.io/badge/Architecture-WSGI%20%2B%20SQLite-orange.svg)]()

> A lightweight, privacy-first resume screening platform that parses PDF & text resumes, extracts candidate credentials, and ranks candidates against job descriptions with transparent, explainable feedback.

---

## ✨ Features

- 📄 **Multi-Format Resume Parsing**: Effortlessly ingest candidate resumes from PDF files (via `pypdf`) or raw pasted text.
- 🤖 **Automated Entity Extraction**: Automatically detects candidate names, contact information (email, phone), technical skills, years of experience, and education credentials.
- 🎯 **Transparent Scoring Algorithm**: Evaluates candidate fit using an explainable weighted breakdown:
  - **Skill Coverage (70%)**: Matches required skill keywords against candidate background.
  - **Experience Alignment (20%)**: Compares candidate years of experience against target role requirements.
  - **Education Credential (10%)**: Assesses degree credentials.
- 💡 **Descriptive Feedback & Insights**: Generates structured match narratives, key strengths, missing skill gaps, sub-score pills, and actionable recommendations (`Strong Match`, `Potential Fit`, `Needs Review`).
- 👁️ **Interactive Candidate Modal**: Click **"Needs Review"** or any candidate match card to inspect the full parsed resume text, metadata badges, contact details, and subscores.
- 🗑️ **Database Management**: One-click option to clear all candidate records from SQLite with user confirmation safeguards.
- 🔒 **100% Local & Private**: Runs entirely on your local machine with an embedded SQLite database (`data/candidates.db`). No candidate data is transmitted to third-party cloud services.

---

## 🏗️ Architecture & Technology Stack

- **Frontend**: Vanilla HTML5, JavaScript (ES6+), and modern CSS3 (Custom design system using `DM Sans`, `DM Mono`, and `Playfair Display` Google Fonts). Responsive grid layout with glassmorphic modal design.
- **Backend API**: Pure Python WSGI HTTP application (`app.py`), keeping memory footprint light and eliminating heavy web framework dependencies.
- **Data Storage**: Local SQLite database (`data/candidates.db`) with auto-initializing schema.
- **Dependencies**: `pypdf` for PDF parsing and `gunicorn` for production deployment.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Git

### Installation & Local Run

1. **Clone the repository:**
   ```bash
   git clone https://github.com/idfcLeo/SmartResumeScanner.git
   cd SmartResumeScanner
   ```

2. **Install dependencies:**
   ```bash
   python -m pip install -r requirements.txt
   ```

3. **Launch the server:**
   ```bash
   python app.py
   ```

4. **Open in browser:**
   Navigate to [http://localhost:8000](http://localhost:8000).

---

## 📡 API Reference

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `GET /api/candidates` | `GET` | Retrieve list of all candidate profiles. |
| `POST /api/candidates` | `POST` | Parse and store candidate profile from JSON text payload. |
| `POST /api/upload` | `POST` | Upload and parse a `.pdf` or `.txt` resume file (`multipart/form-data`). |
| `POST /api/match` | `POST` | Rank candidate profiles against a job description. |
| `POST /api/candidates/clear` | `POST` / `DELETE` | Permanently clear all candidate records from the database. |

---

## 🌐 Cloud Deployment (Render)

This repository includes a pre-configured `render.yaml` manifest for deploying to [Render](https://render.com/).

1. In the Render Dashboard, choose **New +** -> **Blueprints** or **Web Service**.
2. Connect your GitHub repository (`SmartResumeScanner`).
3. Render automatically detects `requirements.txt` and starts the app with Gunicorn.

> ⚠️ **Note**: The demo deployment uses local SQLite storage. For multi-user production environments, connect to a PostgreSQL instance and enforce authentication.

---

## 🛠️ Optional LLM Integration

For production setups looking to complement deterministic scoring with AI insights, submit candidate JSON to an LLM provider using a prompt structured like:

```text
Compare the following candidate profile against the job description. 
Return a JSON object containing:
- score (0-100)
- matched_skills (array)
- missing_skills (array)
- justification (two-sentence explanation)

Candidate Profile: {candidate_json}
Job Description: {job_description}
```

---

## 📝 License

Distributed under the MIT License. See `LICENSE` for more details.

