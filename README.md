# GRC Navigator

GRC Navigator is a polished, source-aware governance, risk, compliance, and security-policy workspace built with FastAPI, SQLite, vanilla JavaScript, and OpenAI.

It is designed as both a useful working prototype and a portfolio project that demonstrates document ingestion, retrieval-augmented generation, source boundaries, compliance workflows, API design, and responsive UI engineering.

## What it includes

- Modern dashboard with a readiness donut and control-family graph
- Document upload for PDF, DOCX, TXT, and Markdown
- Text extraction, chunking, embeddings, semantic retrieval, and citations
- Three Q&A modes:
  - **Organization:** uploaded documents only
  - **GRC Knowledge:** curated public GRC/CMMC summaries only
  - **Combined:** uses both but clearly distinguishes internal policy from general guidance
- Exact unsupported-answer behavior for internal documents:

```text
I don't know based on the provided documents.
```

- Family-level CMMC Level 2 / NIST SP 800-171 Rev. 2 readiness tracking
- POA&M creation, status updates, severity, owner, target date, and closure workflow
- GRC Fundamentals learning page
- CMMC overview with version-awareness notes and official links
- Framework library and portfolio architecture page
- SQLite persistence and recent-activity feed
- Dockerfile, Render Blueprint, health check, and API smoke tests

## Important trust boundaries

The application does not silently mix internal policy and general GRC guidance.

- **Organization mode** answers only from documents uploaded to this workspace.
- **GRC Knowledge mode** answers only from the curated built-in knowledge base.
- **Combined mode** must distinguish organization requirements from general guidance.

The readiness graph is a project-management indicator, not an official CMMC assessment or SPRS score.

## Local setup on macOS

From the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and replace the placeholder with your OpenAI API key:

```env
OPENAI_API_KEY=your_real_key_here
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_CHAT_MODEL=gpt-4o-mini
APP_NAME=GRC Navigator
MAX_UPLOAD_MB=20
```

Run the app:

```bash
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000
```

## Replace the earlier version in your existing GitHub clone

Assuming:

- Your repository is at `~/Security-Policy-Q-A-App`
- This replacement was extracted to `~/Downloads/grc_navigator`

Run:

```bash
cd ~/Security-Policy-Q-A-App
rm -rf app static data tests
rm -f README.md requirements.txt requirements-dev.txt Dockerfile render.yaml Makefile .env.example .gitignore
cp -R ~/Downloads/grc_navigator/app .
cp -R ~/Downloads/grc_navigator/static .
cp -R ~/Downloads/grc_navigator/data .
cp -R ~/Downloads/grc_navigator/tests .
cp ~/Downloads/grc_navigator/README.md .
cp ~/Downloads/grc_navigator/requirements.txt .
cp ~/Downloads/grc_navigator/requirements-dev.txt .
cp ~/Downloads/grc_navigator/Dockerfile .
cp ~/Downloads/grc_navigator/render.yaml .
cp ~/Downloads/grc_navigator/Makefile .
cp ~/Downloads/grc_navigator/.env.example .
cp ~/Downloads/grc_navigator/.gitignore .
```

These commands do not delete your `.git`, `.venv`, or `.env` files.

Reinstall the dependencies and run:

```bash
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Commit the replacement to GitHub

After confirming the app works:

```bash
git status
git add .
git commit -m "Replace prototype with GRC Navigator"
git push origin main
```

## Deploy from GitHub using Render

The included `render.yaml` allows Render to detect the service configuration.

1. Push the project to GitHub.
2. Sign in to Render using GitHub.
3. Choose **New → Blueprint**.
4. Select the repository.
5. Add `OPENAI_API_KEY` when Render requests the secret value.
6. Apply the Blueprint.

Render will build with:

```text
pip install -r requirements.txt
```

and start with:

```text
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### Hosted-storage limitation

This project uses SQLite and local file storage to stay small and understandable. On a cloud host, configure persistent storage if you need uploads and assessment data to survive every redeploy. A production version should use Postgres/pgvector and object storage.

## Run tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Architecture

```text
Browser UI
   ↓
FastAPI REST API
   ├── Document upload and extraction
   ├── Chunking and OpenAI embeddings
   ├── Semantic retrieval and strict grounding
   ├── SQLite documents, chunks, assessments, POA&Ms
   └── Static educational GRC/CMMC knowledge
```

## Production improvements

- Authentication and role-based access control
- Postgres with pgvector
- Object storage with antivirus scanning
- OCR for image-only PDFs
- Background processing for large documents
- Immutable audit events
- Evidence attachments and control mapping
- Framework-specific requirement catalogs
- Assessment exports and executive reports
- Automated dependency, security, and accessibility checks

## Disclaimer

This application is an educational and workflow prototype. It does not provide legal advice, guarantee compliance, or replace a qualified assessor. Contract language and current authoritative sources control.
