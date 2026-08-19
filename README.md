# Smart Resume Screener

A local web app that parses PDF or text resumes, stores structured candidate data in SQLite, and ranks candidates against a job description with explainable results.

## Run it

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open `http://localhost:8000`.

## Deploy a demo to Render

This project includes `render.yaml` for Render. In the Render dashboard, create a
new **Web Service**, connect the GitHub repository, and deploy the `main` branch.
Render installs `requirements.txt` and starts the app with Gunicorn automatically.

> This is a demo deployment. Candidate data is stored in local SQLite and the app
> has no authentication, so do not upload real resumes to a public deployment.

## Architecture

- **Web UI:** static HTML, CSS, and vanilla JavaScript dashboard.
- **API:** a dependency-light Python WSGI application.
- **Parsing:** `pypdf` extracts PDF text; regex-based extraction finds contact details, skills, years of experience, and education.
- **Storage:** SQLite at `data/candidates.db`.
- **Matching:** weighted, explainable skill (70%), experience (20%), and education (10%) scoring. This runs locally, without sending resume data anywhere.

## Optional LLM prompt

For a production LLM integration, submit only the minimum necessary candidate data with a prompt such as:

```text
Compare this candidate profile with the job description. Return JSON with score (0-100), matched_skills, missing_skills, and a two-sentence justification. Do not infer skills or qualifications absent from the resume.
```

Validate the returned JSON and retain the deterministic score as a fallback/audit signal.
