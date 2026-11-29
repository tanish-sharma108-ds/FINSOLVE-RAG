# FINSOLVE-RAG — Role-Based Access Control (RBAC) RAG Chatbot

A full-stack **Retrieval-Augmented Generation (RAG)** chatbot with **Role-Based Access Control (RBAC)** built using **FastAPI**, **Streamlit**, **ChromaDB**, **SentenceTransformers**, and **Groq**.

Each user is authenticated and restricted to retrieving answers only from documents belonging to their authorized departments, with source chunk citations.

---

## Architecture

```text
┌────────────┐
│    User    │
└──────┬─────┘
       │
       ▼
┌──────────────────────┐
│     Streamlit UI     │  (app/ui.py)
└──────┬───────────────┘
       │ HTTP + Basic Auth
       ▼
┌──────────────────────┐
│   FastAPI Backend    │  (app/main.py)
│  Auth + RBAC + API   │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐
│     RAG Pipeline     │  (app/services/rag.py)
│  Metadata-Filtered   │
│      Retrieval       │
└──────┬───────────────┘
       │
       ├──────────────────► ChromaDB Vector Store (app/services/vectorstore.py)
       │                    Embeddings: all-MiniLM-L6-v2
       │
       └──────────────────► Groq LLM API (app/services/llm.py)
                            Model: llama-3.3-70b-versatile
```

---

## Tech Stack

- **Backend:** FastAPI, Uvicorn, Pydantic, Python-dotenv
- **Frontend:** Streamlit
- **Vector Store:** ChromaDB (local persistent storage)
- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2`
- **LLM:** Groq (`llama-3.3-70b-versatile`) via `langchain-groq` / `groq`
- **Data Processing:** Pandas

---

## Project Structure

```text
.
├── app/
│   ├── main.py                  # FastAPI app, auth, /chat, /query, /ingest, /health
│   ├── ui.py                    # Streamlit frontend
│   ├── services/
│   │   ├── llm.py               # Groq LLM client
│   │   ├── rag.py               # RBAC role mapping & RAG pipeline
│   │   └── vectorstore.py       # ChromaDB wrapper & SentenceTransformer embeddings
│   └── utils/
│       └── loader.py            # Markdown & CSV document loader
├── scripts/
│   └── ingest.py                # Standalone ingestion script
├── resources/
│   └── data/                    # Department documents (markdown / csv)
├── tests/                       # Test suite
├── .gitignore
├── pyproject.toml
└── requirements.txt
```

---

## Role-Based Access Control (RBAC)

Document access is enforced via metadata filtering (`department`) in `app/services/rag.py`:

| Role | Accessible Departments |
|---|---|
| `finance` | `finance`, `general` |
| `marketing` | `marketing`, `general` |
| `hr` | `hr`, `general` |
| `engineering` | `engineering`, `general` |
| `employee` | `general` |
| `c_level` / `admin` | `finance`, `marketing`, `hr`, `engineering`, `general` + `/ingest` endpoint |

---

## Local Setup & Running the Project

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd <repo-folder>
```

### 2. Create and activate a virtual environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
Create a `.env` file in the project root (never commit this file to Git):

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHROMA_PERSIST_DIR=./chroma_db
```

### 5. Ingest documents into ChromaDB
Place your department documents under `resources/data/<department>/` (`.md`, `.markdown`, `.txt`, or `.csv`), then run:

```bash
python scripts/ingest.py
```

*(Alternatively, once the backend is running, an `admin` / `c_level` user can trigger ingestion from the Streamlit sidebar or `POST /ingest`.)*

### 6. Start the FastAPI backend
```bash
python -m uvicorn app.main:app --reload
```
The API will be available at `http://127.0.0.1:8000` (health check: `http://127.0.0.1:8000/health`).

### 7. Start the Streamlit UI
Open a second terminal, activate the virtual environment, and run:
```bash
streamlit run app/ui.py
```

---

## Demo Accounts (Local Testing Only)

The starter `app/main.py` includes sample in-memory accounts for local testing. **Replace this with a real authentication provider and hashed credentials before any production use.**

| Username | Password | Role |
|---|---|---|
| `Tony` | `password123` | `engineering` |
| `Peter` | `pete123` | `engineering` |
| `Bruce` | `securepass` | `marketing` |
| `Sid` | `sidpass123` | `marketing` |
| `Sam` | `financepass` | `finance` |
| `Natasha` | `hrpass123` | `hr` |
| `Admin` | `adminpw` | `c_level` |

---

## Output Screenshots

### 1. Main Chat Interface
![Access Denied](assets/rag1.jpg)

### 2. Role-Based Access & Sidebar
![Role-Based Access Success](assets/rag2.jpg)

---

## Security & Secret Management

- **Never commit `.env` or API keys:** `.env` and `*.env` are listed in `.gitignore`. Always use placeholder values in documentation.
- **Vector store persistence:** `chroma_db/` is ignored in `.gitignore` so indexed embeddings and document chunks are not pushed to GitHub.
- **Private datasets:** If you replace the sample files in `resources/data/` with proprietary or sensitive company data, add `resources/data/` to `.gitignore` before pushing.
- **Production hardening:** Replace the in-memory `users_db` in `app/main.py` with a proper database, password hashing, and token-based auth (e.g., JWT/OAuth2).
