# Security Policy Q&A App

A full working web app that lets users upload internal security policy documents and ask questions about them.

The app uses retrieval-augmented generation:

1. Upload documents.
2. Extract text.
3. Split text into chunks.
4. Create embeddings.
5. Retrieve the most relevant chunks for a question.
6. Answer only from those chunks.
7. Show citations/source references.

If the answer is not supported by the uploaded documents, the assistant is instructed to say:

```txt
I don't know based on the provided documents.
```

## Supported files

- `.pdf`
- `.docx`
- `.txt`
- `.md`

## Tech stack

- FastAPI backend
- Vanilla HTML/CSS/JavaScript frontend
- OpenAI embeddings
- OpenAI chat completion
- Local JSON vector index

## Setup

### 1. Extract the ZIP

Unzip the project and open the folder:

```bash
cd security_policy_qa_app
```

### 2. Create a virtual environment

Mac/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create your environment file

```bash
cp .env.example .env
```

On Windows, you can copy the file manually and rename it to `.env`.

Edit `.env` and add your OpenAI API key:

```env
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_CHAT_MODEL=gpt-4o-mini
```

### 5. Run the app

```bash
uvicorn app.main:app --reload
```

Open this in your browser:

```txt
http://localhost:8000
```

## How to use

1. Upload one or more policy documents.
2. Wait for indexing to complete.
3. Ask a question, such as:
   - What is the password policy?
   - How do I report an incident?
   - Who approves privileged access?
4. Review the answer and citations.

## Production notes

This is a small but complete working version. For production use, improve it with:

- Authentication
- Role-based document permissions
- Postgres + pgvector instead of local JSON
- Background jobs for large uploads
- OCR for scanned PDFs
- Better citation highlighting
- Audit logging
- Rate limiting
- File size limits
