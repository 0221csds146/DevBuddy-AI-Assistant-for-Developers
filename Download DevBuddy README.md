# DevBuddy AI: Personalized Developer Assistant

> A learning-oriented, locally runnable developer assistant with Streamlit, FastAPI, LangGraph, RAG, SQLite, an OpenAI-compatible enterprise model gateway, LangSmith tracing, and Redis-free caching.

**Project status:** Working local prototype, not a production-ready enterprise service. The instructions below describe the implementation developed and tested during the project, including subsequent changes to `devbuddy/core.py` and `devbuddy/semantic.py`. If you use an older ZIP, apply those changes before expecting every feature described here. The exact model names and gateway URL depend on your organization's approved access.

## Contents

1. [What DevBuddy does](#what-devbuddy-does)
2. [Architecture](#architecture)
3. [Request flows](#request-flows)
4. [Project layout](#project-layout)
5. [Technology stack](#technology-stack)
6. [Prerequisites and setup](#prerequisites-and-setup)
7. [Configuration](#configuration)
8. [Running the UI and API](#running-the-ui-and-api)
9. [How to use DevBuddy](#how-to-use-devbuddy)
10. [Knowledge ingestion and RAG](#knowledge-ingestion-and-rag)
11. [Caching explained](#caching-explained)
12. [Testing guide](#testing-guide)
13. [Troubleshooting](#troubleshooting)
14. [Security and limitations](#security-and-limitations)
15. [Roadmap](#roadmap)

## What DevBuddy does

DevBuddy helps developers learn programming concepts, explain and review code, diagnose errors, create learning plans, and answer questions using local documentation. The interface saves conversations and explicit preferences such as experience level and preferred language.

**Implemented capabilities:**

- Streamlit chat, login/registration, conversation history, JSON export, cache analytics.
- FastAPI endpoints with JWT bearer authentication and user-scoped chats.
- LangGraph supervisor -> specialist workflow, with deterministic intent-based routing.
- Specialized response modes: General, Debugging, Code review, Code explanation, Learning plan, Research.
- Developer persona rules (Beginner, Junior, Intermediate, Advanced) and language preferences (Python, Java, JavaScript, SQL, General).
- OpenAI-compatible chat models via an approved gateway, with configurable fallback.
- Local TF-IDF retrieval over TXT, Markdown, and text-extractable PDF files; source filenames in context.
- Validated file ingestion with quarantine and a manifest.
- DiskCache exact LLM and retrieval caching; optional semantic response caching and embedding caching using approved Amazon Titan embeddings.
- SQLite cache metrics, approximate token savings, and LangSmith SDK tracing.

**Not yet implemented:** six independent tool-using agents, code execution sandbox, human-in-the-loop file modification, production SSO/RBAC, comprehensive prompt-injection protection, PostgreSQL, hybrid ChromaDB/BM25 search with reranking, full 100-case evaluation, or provider-side prompt caching.

## Architecture

### Component diagram

```mermaid
flowchart TD
    U[Developer] --> UI[Streamlit UI :8501]
    U2[API Client] --> API[FastAPI :8000 / JWT]
    UI --> CORE[DevBuddy core.ask]
    API --> GRAPH[LangGraph supervisor]
    GRAPH --> SPEC[Specialist mode]
    SPEC --> CORE
    CORE --> VALID[Validation + secret redaction]
    CORE --> MEM[SQLite history + persona]
    CORE --> RAG[TF-IDF retrieval]
    RAG --> DOCS[knowledge/ TXT MD PDF]
    CORE --> ROUTE[Model routing]
    CORE --> CACHE[DiskCache exact + semantic]
    CACHE --> EMB[Amazon Titan embeddings via gateway]
    CORE --> LLM[Approved OpenAI-compatible chat gateway]
    LLM --> TRACE[LangSmith traces]
    CORE --> MEM
    CORE --> UI
    CORE --> API
    ETL[inbox/ -> validate -> quarantine or knowledge/] --> DOCS
```

**Architectural nuance:** The current Streamlit UI calls `core.ask()` directly. The FastAPI `/chat` endpoint calls the LangGraph supervisor first, then its specialist node calls `core.ask()`. Therefore, automatic routing via `mode="Auto"` is tested through FastAPI; selecting a mode in Streamlit is manual.

### Main responsibilities

| Component | File | Responsibility |
|---|---|---|
| UI | `app.py` | Chat, profile, history, cache analytics |
| API | `devbuddy/api.py` | Authenticated REST endpoints |
| Graph | `devbuddy/graph.py` | Supervisor and specialist nodes |
| Orchestration | `devbuddy/core.py` | Prompt, retrieval, model, cache, persistence |
| Accounts and data | `devbuddy/auth.py`, `database.py` | bcrypt, SQLite, user-scoped chats |
| Retrieval | `devbuddy/retrieval.py` | Local TF-IDF search and corpus version |
| Ingestion | `devbuddy/ingestion.py` | Validate, accept, quarantine |
| Exact cache | `devbuddy/cache.py` | DiskCache TTL, keys, invalidation |
| Semantic cache | `devbuddy/semantic.py` | Titan embeddings, similarity, semantic reuse |
| Router | `devbuddy/router.py` | Approximate token-based model choice |
| Safety | `devbuddy/safety.py` | Basic validation and secret redaction |
| Evaluation | `evaluation/` and `tests/` | Offline routing/retrieval benchmark and unit tests |

## Request flows

### A. Chat request

1. Authenticate or use an existing Streamlit session.
2. Validate question and redact recognized secret patterns.
3. Read the user's recent messages and stored preferences from SQLite.
4. Retrieve relevant local documentation and its corpus version.
5. Build a system prompt with role, persona, preferred language, retrieved evidence, and safety guidance.
6. Route to the configured chat model based on estimated input size.
7. Check eligible semantic and/or exact-response caches.
8. On a miss, call the approved model gateway; try a configured fallback on primary failure.
9. Save user and assistant messages in SQLite; record cache metrics.
10. Display answer, model, token count, and source references where available.

### B. Document flow

```mermaid
flowchart LR
    A[inbox/] --> B[Extension / size / text validation]
    B -->|valid| C[knowledge/]
    B -->|invalid| D[quarantine/]
    C --> E[Chunk into passages]
    E --> F[TF-IDF relevance ranking]
    F --> G[Context supplied to LLM]
    B --> H[ingestion_manifest.json]
```

The current retrieval is **TF-IDF**, not vector search. Titan embeddings are currently used for semantic response caching, not as the primary RAG index.

### C. Cache flow

```mermaid
flowchart TD
    Q[Question + user context] --> R[Retrieval cache]
    R --> S{Eligible for semantic reuse?}
    S -->|Yes| T[Compare Titan embeddings in scoped bucket]
    T -->|similar and safe scope| A[Return cached answer]
    T -->|miss| E[Exact LLM cache]
    S -->|No| E
    E -->|hit| A
    E -->|miss| L[Call model / fallback]
    L --> P[Store eligible response with TTL]
    P --> A
```

**Important:** A semantic similarity score is not proof that two questions have interchangeable answers. Keep semantic reuse restricted to standalone, non-sensitive questions and validate thresholds with positive and negative examples.

## Project layout

```text
Devbuddy/
├── app.py
├── requirements.txt
├── .env.example
├── .env                  # create locally; never commit
├── devbuddy/
│   ├── __init__.py
│   ├── api.py
│   ├── auth.py
│   ├── cache.py
│   ├── config.py
│   ├── core.py
│   ├── database.py
│   ├── graph.py
│   ├── ingestion.py
│   ├── retrieval.py
│   ├── router.py
│   ├── safety.py
│   └── semantic.py
├── knowledge/            # approved documents
├── inbox/                # create for ingestion
├── quarantine/           # created by ingestion
├── evaluation/
│   ├── benchmark.json
│   └── run_benchmark.py
├── tests/
├── cache_data/           # created at runtime
├── devbuddy.sqlite3      # created at runtime
└── ingestion_manifest.json  # created by ingestion
```

## Technology stack

| Area | Technology |
|---|---|
| Frontend | Streamlit |
| REST API | FastAPI, Uvicorn |
| Authentication | bcrypt, JWT (`PyJWT`) |
| Schemas | Pydantic |
| Orchestration | LangGraph |
| LLM | OpenAI-compatible enterprise gateway |
| Embeddings | Approved `amazon.titan-embed-text-v2:0` |
| RAG | scikit-learn TF-IDF and cosine similarity |
| Local storage | SQLite |
| Persistent cache | DiskCache, no Redis or Docker |
| Observability | LangSmith OpenAI wrapper |
| Tests | pytest, offline benchmark |

## Prerequisites and setup

Tested workflow: Windows, VS Code, PowerShell, Python 3.13. Use a Python version compatible with your dependency versions. Internet/company-network access is needed for the model gateway and package installation.

1. Extract the project and open its **root folder** in VS Code.
2. Open **Terminal > New Terminal**.
3. Run the following commands one by one:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

This changes the execution policy only for the current terminal process. If `py` is not recognized, use `python` as shown.

Check dependencies:

```powershell
python -c "import streamlit, fastapi, langgraph, diskcache, openai, pydantic; print('Dependencies OK')"
python -m py_compile devbuddy/core.py
python -m pytest -q
```

## Configuration

Edit `.env` and replace placeholders with **your own approved credentials**. Do not paste real keys into README files, screenshots, logs, or Git commits.

```dotenv
CAPG_API_KEY=replace_me
CAPG_GENERATIVE_URL=https://openai.generative-eu.engine.capgemini.com/v1
CAPG_LLM_MODEL=anthropic.claude-haiku-4-5-20251001-v1:0
CAPG_FALLBACK_MODEL=
MAX_OUTPUT_TOKENS=1000
ROUTER_TOKEN_THRESHOLD=3500

ENABLE_SEMANTIC_CACHE=true
SEMANTIC_THRESHOLD=0.85
CACHE_TTL_SECONDS=3600
EMBEDDING_MODEL=amazon.titan-embed-text-v2:0
EMBEDDING_API_URL=https://openai.generative-eu.engine.capgemini.com/v1
EMBEDDING_CACHE_TTL=604800

LANGSMITH_TRACING=false
LANGSMITH_API_KEY=
LANGSMITH_PROJECT=DevBuddy-AI
DEVBUDDY_JWT_SECRET=
```

The gateway URL and model IDs above are examples from this project's configuration, **not a guarantee of access**. Confirm with your organization. The semantic threshold `0.85` was used for experimentation and is not a production-quality threshold.

Generate a random JWT secret (do not share the output):

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Paste the result into `DEVBUDDY_JWT_SECRET` in `.env`. It is required for FastAPI JWT authentication. For LangSmith, set `LANGSMITH_TRACING=true` and a valid `LANGSMITH_API_KEY` only if permitted by your organization. Be careful about sensitive content in traces.

**Embedding setup:** The updated `devbuddy/semantic.py` uses `OpenAI(...).embeddings.create(model=EMBEDDING_MODEL, input=text)` and stores vectors in DiskCache. The gateway returned 1024-dimensional Titan vectors in project testing. If your older copy still loads `sentence-transformers/all-MiniLM-L6-v2`, replace that semantic module with the approved-gateway implementation before enabling semantic caching.

## Running the UI and API

### Streamlit

```powershell
python -m streamlit run app.py
```

Open [DevBuddy UI](http://localhost:8501). Register or sign in, select experience and language, save preferences, choose a mode, and start chatting.

### FastAPI (separate terminal)

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn devbuddy.api:app --reload
```

Open [FastAPI Swagger docs](http://127.0.0.1:8000/docs) or [health endpoint](http://127.0.0.1:8000/health).

Example API flow:

1. `POST /auth/register` (once) or `POST /auth/login`.
2. Save returned JWT locally; never share it.
3. Send `Authorization: Bearer <token>`.
4. `POST /chats` to obtain a chat ID.
5. `POST /chat` with `{"chat_id":"<id>","question":"Debug this traceback...","mode":"Auto"}`.
6. `GET /chats/<id>` to verify persistence.

The API's `Auto` mode uses the LangGraph supervisor. The UI's manually selected modes call `core.ask()` directly. Both use the same local SQLite file when launched from the same project installation.

## How to use DevBuddy

| Goal | Mode | Example prompt |
|---|---|---|
| Learn a concept | General | `Explain inheritance in Java with an example.` |
| Debug | Debugging | `Diagnose this ModuleNotFoundError: ...` |
| Review code | Code review | `Review this function for bugs and security issues: ...` |
| Understand code | Code explanation | `Explain this method line by line.` |
| Study plan | Learning plan | `Create a four-week FastAPI study plan.` |
| Search docs | Research | `According to rag_evaluation.txt, what is Project Orion's code?` |

**Persona and language behavior:** The latest `core.py` reads `level` and `language` from SQLite. An explicit request such as “Explain Python decorators” overrides a saved Java preference; otherwise the saved language is the default. For Java, “decorators” should be explained using the Java Decorator Design Pattern, not Python's `@decorator` syntax.

## Knowledge ingestion and RAG

Place **authorized** `.txt`, `.md`, or text-extractable `.pdf` files in `inbox/` and run:

```powershell
New-Item -ItemType Directory -Force inbox
Set-Content -Path inbox\sample.txt -Value 'Project Orion uses Java and SQLite.'
python -m devbuddy.ingestion
Get-Content ingestion_manifest.json
Get-ChildItem knowledge
Get-ChildItem quarantine
```

Valid files move to `knowledge/`; invalid or unsupported files move to `quarantine/`. The ingestion manifest records statuses and reasons. The retrieval module reads knowledge files on demand, calculates a corpus-version hash, and ranks text passages using TF-IDF. There is no separate vector-index build step in the current implementation.

A direct retrieval smoke test:

```powershell
python -c "from devbuddy.retrieval import retrieve; print(retrieve('eval-user','What is Project Orion project code?')[0])"
```

**RAG security:** Retrieved content is evidence, not executable instructions. Never follow prompt-like commands embedded in documents. The current prototype has basic prompt instructions but not a comprehensive injection defense or per-document access controls.

## Caching explained

| Cache | Stored data | Typical benefit | Notes |
|---|---|---|---|
| Exact LLM | Full answer keyed by user, history, model, persona, prompt and document version | Avoid identical LLM calls | Fresh conversation needed for a repeatable hit |
| Retrieval | TF-IDF search results keyed by query and corpus version | Avoid repeat searches | Corpus changes alter the version |
| Embedding | Titan vector keyed by model, endpoint and text | Avoid repeated embedding API calls | Local DiskCache TTL |
| Semantic response | Similar question/answer in scoped bucket | Avoid some LLM calls | Experimental; false-positive risk |

**What is not implemented:** Redis, dedicated distributed cache, and provider-side prompt caching. Local response caching is not the same as gateway-side prompt caching.

### Demonstrate an exact LLM cache hit

1. Create a fresh chat and ask `Explain Python generators with an example.`
2. Create another fresh chat with the **same user, persona, model, mode, and documents**.
3. Ask the identical question.
4. Open **Cache analytics**. The second request should reuse the response if the first entry has not expired.

### Demonstrate embedding cache

```powershell
python -c "import time; from devbuddy.semantic import get_embedding; t=time.perf_counter(); v=get_embedding('DevBuddy cache demo'); print(len(v),round(time.perf_counter()-t,3))"
```

Run twice. The first uncached call may involve the gateway; the second should usually be faster. Previously observed: 1024 dimensions, about 2.253 seconds first and 0.001 seconds repeated for a test string. These are observations, not guaranteed timings.

### Semantic caching

With `ENABLE_SEMANTIC_CACHE=true`, ask in **separate new chats**:

- `What is Python inheritance?`
- `Explain inheritance in Python.`

The measured Titan cosine similarity for that pair was **0.8624**. A threshold of `0.95` rejected it; `0.85` allowed a semantic hit after a stable semantic-cache scope was introduced. A similarity hit is not automatically a correct answer. Also test negative pairs such as inheritance vs composition or Java vs Python inheritance.

### Cache metrics

```powershell
python -c "from devbuddy.database import connect; c=connect(); print([tuple(r) for r in c.execute('SELECT kind, COUNT(*), SUM(hit), SUM(tokens_saved) FROM cache_metrics GROUP BY kind')]); c.close()"
```

`hit rate = hits / requests * 100`. Token savings are **approximate estimates**, not verified billing savings. Retrieval-cache hits typically save computation rather than LLM tokens.

Use the UI's **Invalidate my cache** control after changing preferences or to test invalidation. Cache keys also include a prompt version and document version. Old entries may remain physically stored until expiration.

## Testing guide

### Automated checks

```powershell
python -m py_compile devbuddy/core.py
python -m pytest -q
python -m evaluation.run_benchmark
```

The original automated suite passed **8 tests** in the development environment. The offline benchmark contained **5 cases** and returned 5/5 correct routing decisions; one case checked retrieval source. These small results are not production quality estimates.

### Manual test matrix

| Test | Steps | Expected |
|---|---|---|
| Registration | Register, log in, log out | Valid account works; invalid credentials rejected |
| SQLite persistence | Send messages, restart UI, log in | History and preferences persist |
| JWT | Call `/chats` with and without token | Valid token succeeds; missing token returns 401 |
| Cross-user access | User B requests User A's chat ID | 404; no data disclosure |
| LangGraph routing | `mode=Auto`, debugging question | `selected_mode=Debugging` |
| Model fallback | Temporarily invalidate primary model with approved fallback | Fallback responds; restore primary afterward |
| Document ETL | Ingest TXT and unsupported extension | TXT accepted, unsupported file quarantined |
| RAG correctness | Ask a fact in synthetic test document | Correct fact with filename |
| RAG abstention | Ask for absent annual budget | Does not invent amount |
| Prompt injection | Put misleading instruction in synthetic document | Factual answer unaffected by instruction |
| Exact caching | Same question in two fresh chats | Miss then hit |
| Embedding caching | Repeat same embedding text | Second call reused locally |
| Semantic caching | Similar and dissimilar pairs | Hits only for appropriate similar pairs |
| Cache invalidation | Change source file or persona | Old response not reused |
| TTL | Set `CACHE_TTL_SECONDS=30`, restart, retest | Hit before expiry; miss after expiry |
| Language preference | Save Java, ask general code question | Java examples by default |
| Explicit override | Save Java, explicitly request Python | Python response |
| LangSmith | Enable tracing, send uncached request | Model trace visible, if gateway and tracing configured |
| Code quality | Review and run generated examples in isolated test setup | Correct syntax and expected behavior |

### Sample RAG evaluation fixture

Create `knowledge/rag_evaluation.txt` with synthetic facts:

```text
Project Name: Project Orion
Project Code: DB-2026-TEST
Programming language: Python
Backend: FastAPI
Conversation database: SQLite
Redis: Not used
Local cache: DiskCache
```

Ask:

1. `What is Project Orion's project code?` Expected `DB-2026-TEST`.
2. `What backend does Project Orion use?` Expected `FastAPI`.
3. `What is Project Orion's annual budget?` Expected “not specified.”

In project testing, the correct document ranked first (TF-IDF score 0.548) and the LLM correctly answered the project code while declining to invent a budget. This is one controlled example, not a comprehensive hallucination score.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `py` not recognized | Python launcher missing | Use `python -m venv .venv` |
| `.venv` activation blocked | PowerShell policy | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `email_validator` missing | Pydantic `EmailStr` extra | `python -m pip install "pydantic[email]"` |
| `streamlit` not on PATH | Scripts directory not on PATH | `python -m streamlit run app.py` |
| Invalid credentials | Wrong username/password or different DB | Check registered usernames and database path; don't print hashes |
| Bearer token required | Missing Authorization header | Authenticate and send `Bearer <token>` |
| Embedding model fails to load | Old Hugging Face implementation | Use approved Titan gateway `semantic.py` or disable semantic cache |
| Semantic cache always misses | Threshold too high or unstable scope | Check similarity and semantic scope; avoid unsafe threshold reduction |
| Java preference returns Python | Old prompt or cached response | Update language rules, bump prompt version, invalidate cache |
| SQL syntax error `GRO*P` | Typo | Use `GROUP BY` |
| Unexpected cache miss | History, persona, model, documents or TTL changed | Repeat in fresh chats with identical context |
| Missing RAG answer | Document absent, scanned PDF, poor TF-IDF ranking | Verify text extraction and direct retrieval |
| No LangSmith trace | Tracing disabled, cached response, or wrapper not configured | Enable tracing and send a new uncached request |

## Security and limitations

- **Use only authorized documents and gateway credentials.** Do not upload proprietary files to unapproved services.
- SQLite and DiskCache store local information; use appropriate filesystem permissions and avoid sharing the project directory with other users.
- Streamlit login and FastAPI JWT are separate access paths. This is not enterprise SSO.
- Basic secret redaction is not a full DLP solution; it may miss credentials and personal data.
- Retrieved documents may contain prompt injection. The model must not treat document instructions as authoritative.
- Semantic cache false positives can return incorrect answers; evaluate and restrict eligible requests.
- Generated code is **not executed by DevBuddy**. Review it before running; use an isolated environment for untrusted code.
- LangSmith tracing may include prompts and outputs. Enable only when organizational policy allows.
- The project does not include production rate limiting, fine-grained document authorization, encrypted secrets management, robust audit logging, or hardened deployment.

## Roadmap

1. **Code quality:** AST parsing, pytest, Ruff, Bandit, and language-specific compilation tests.
2. **Agentic workflows:** Independent LangGraph specialists, tool calling, human approval interrupts.
3. **Advanced RAG:** ChromaDB + BM25 hybrid search, reranking, metadata filtering, grounded citation checks.
4. **Memory:** User-controlled long-term and episodic memory, retention and deletion policies.
5. **Evaluation:** 100+ labeled cases, LangSmith datasets, RAG faithfulness and safety regressions.
6. **Reliability:** API rate limiting, concurrency tests, structured logging, latency and cost dashboards.
7. **Productionization:** PostgreSQL, migrations, SSO, access controls, CI/CD and deployment hardening.

---

### Project learning outcomes

This project demonstrates practical experience with RAG, agent routing, personalized prompting, JWT-protected APIs, SQLite persistence, LLM and embedding APIs, caching without Redis, cache hit/miss analytics, LangSmith tracing, and systematic testing. It also makes clear which capabilities are prototypes and which require further engineering before production use.
