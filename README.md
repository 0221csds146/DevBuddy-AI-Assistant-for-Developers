# DevBuddy AI 2.0 (no Redis)

Complete local starter implementation: Streamlit UI, SQLite users and conversation history, persona preferences, developer assistant modes, local document retrieval, DiskCache exact LLM and retrieval caches, optional semantic cache, cache metrics, model routing and fallback.

## Windows PowerShell setup
```powershell
cd DevBuddy2
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit `.env` with your **own** valid Capgemini OpenAI-compatible gateway credentials. Model IDs are examples; change to the models your gateway actually supports. Never share `.env`.

```powershell
python -m pytest -q
python -m streamlit run app.py
```
Visit http://localhost:8501. Register, sign in, select a mode and ask questions. Put authorized `.txt`, `.md`, or text-based `.pdf` documents in `knowledge/`.

## Cache behavior
- Exact LLM cache: DiskCache stores responses for 1 hour by default. Keys include user, conversation history, persona, model, retrieved documents and prompt version. Repeat the *same question in a fresh conversation with the same settings* to demonstrate a hit. Repeating in the same conversation changes the history and correctly causes a miss.
- Retrieval cache: stores ranked TF-IDF passages using query, user, and content-hash of the knowledge files.
- Semantic cache: set `ENABLE_SEMANTIC_CACHE=true` to enable. Downloads a local sentence-transformer model on first use; isolated to standalone questions with no chat history, and experimental threshold 0.95. Do not use for sensitive or code-specific responses without further evaluation.
- Cache analytics: displays hits, misses (requests minus hits), hit percentage, estimated tokens avoided and shared disk usage. Cache invalidation button increments a per-user generation; old entries remain on disk until expiration.
- Provider-side prompt caching is NOT implemented: it depends on gateway support.
- Embedding caching is NOT implemented separately in this version; semantic cache stores vectors in its bucket. Add a dedicated embedding cache for larger workloads.

## Agentic and security scope
The modes use specialized prompts and a router, not true LangGraph multi-agent execution. LangGraph is listed as a future integration dependency; there is no automatic file editing or code execution. The basic secret redactor is not a DLP system. No SSO, JWT, document access control, rate limiting, production audit logging, approval workflow, or complete evaluation benchmark is provided. Use only authorized documents and run locally for learning.

## Tests
`python -m pytest -q` tests key stability, basic secret redaction, input validation, token estimation, and local document loading. LLM calls need a valid gateway and have not been integration-tested.

## 2.1 architecture additions
- **LangGraph**: `devbuddy/graph.py` runs a supervisor and a specialist node; deterministic routing based on intent keywords, rather than a trained classifier.
- **FastAPI + JWT**: `python -m uvicorn devbuddy.api:app --reload`. Set `DEVBUDDY_JWT_SECRET` (at least 32 random characters) in `.env`. Visit `/docs` for API examples. The Streamlit frontend continues using its local login flow, not FastAPI JWT.
- **Document ETL**: Place authorized files in `inbox/` and run `python -m devbuddy.ingestion`; accepted files move into `knowledge/`, rejected files into `quarantine/`. An ingestion manifest records outcomes.
- **Offline evaluation**: `python -m evaluation.run_benchmark` checks 5 representative routing/retrieval cases. It is not the proposed 100-case benchmark.

### Still planned, not represented as implemented
PostgreSQL migration, ChromaDB hybrid vector search, Cross-Encoder reranking, real sandboxed tool execution, LangGraph human approval interrupts, dedicated embedding cache, advanced safety middleware, provider prompt caching, comprehensive LangSmith/Ragas evaluations, CI/CD and enterprise SSO. No user code is executed automatically.

