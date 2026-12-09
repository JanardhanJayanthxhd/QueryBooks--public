# QueryBooks Backend

The backend is a FastAPI service for authentication, library and PDF management, and document-grounded chat. PostgreSQL with the `pgvector` extension stores relational data and embeddings; Redis provides chat caching.

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL with `pgvector`
- Redis
- An LLM provider: OpenAI or a running Ollama server
- Google and GitHub OAuth application credentials

## Setup

Run these commands from the `backend` directory.

1. Create a local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Configure `.env`:
   - Set PostgreSQL connection values (`POSTGRESQL_DB_NAME`, `POSTGRESQL_PORT`, `POSTGRESQL_HOST`, and `POSTGRESQL_PWD`) and create the database with the `vector` extension enabled.
   - Set `FE_URL` to the frontend origin, normally `http://localhost:5173`.
   - Configure Google and GitHub client credentials, callback URLs, and a unique `OAUTH_STATE_SECRET_KEY`.
   - Choose `LLM_PROVIDER=openai` or `LLM_PROVIDER=ollama`, then fill in the corresponding model settings and credentials.
   - Configure Redis connection values. For local Redis, use `REDIS_HOST=localhost`.
   - Optionally set `STORAGE_DIR` for durable uploaded PDF storage (defaults to `./storage`).

   The OAuth callback URLs used by the local backend are:

   - Google: `http://localhost:5002/auth/google/callback`
   - GitHub: `http://localhost:5002/auth/github/callback`

   Register the matching callback URL in each OAuth provider's application settings.

3. Install dependencies and apply database migrations:

   ```powershell
   uv sync
   uv run alembic upgrade head
   ```

4. Start the API:

   ```powershell
   uv run uvicorn src.api.main:app --host 0.0.0.0 --port 5002 --reload
   ```

Apply the Procrastinate queue schema once, then start a worker in another terminal.
The API and worker must use the same PostgreSQL database and `STORAGE_DIR`:

```powershell
uv run python -m procrastinate --app=src.api.main.procrastinate_app schema --apply
uv run python -m procrastinate --app=src.api.main.procrastinate_app worker
```

The API is available at `http://localhost:5002`; interactive OpenAPI docs are at `http://localhost:5002/docs`.

## Tests

Run the backend test suite from this directory:

```powershell
uv run pytest
```

## Architecture

### Layers

Each request flows left to right through four layers. Routers handle HTTP, services hold the business logic, repositories talk to storage, and the last column is the data and external services.

```mermaid
flowchart LR
    Client["Frontend"] --> App["FastAPI app<br/>CORS, sessions, error handler<br/>auth guard: cookie session or Bearer JWT"]

    subgraph Routers["1. Routers"]
        R1["user.py, auth.py<br/>accounts and OAuth"]
        R2["books.py, data.py<br/>library and uploads"]
        R3["chat.py<br/>per-book RAG chat"]
    end

    subgraph Services["2. Services"]
        S1["UserService<br/>AuthService"]
        S2["BookService<br/>DataService<br/>JobService"]
        S3["AI service<br/>rewrite, retrieve, answer<br/>chat cache"]
    end

    subgraph Workers["Procrastinate Workers"]
        W1["ingest_book<br/>chunk & batch embed"]
        W2["cleanup_book<br/>vectors, cache, file, row"]
    end

    subgraph Repos["3. Repositories"]
        P1["UserRepository<br/>AuthRepository"]
        P2["BookRepository<br/>DataRepository"]
        P3["Provider factory<br/>OpenAI or Ollama"]
    end

    subgraph Stores["4. Data and external"]
        PG[("PostgreSQL<br/>users, books, sessions")]
        PGV[("pgvector<br/>embeddings")]
        RD[("Redis<br/>chat cache")]
        LLM["OpenAI or Ollama"]
        OA["Google and GitHub<br/>OAuth"]
    end

    App --> R1 & R2 & R3
    R1 --> S1 --> P1 --> PG
    S1 --> OA
    R2 --> S2 --> P2
    S2 --> W1 & W2
    W1 & W2 --> P2
    P2 --> PG & PGV
    R3 --> S3
    S3 -->|"ownership check"| S2
    S3 -->|"similarity search"| P2
    S3 --> P3 --> LLM
    S3 --> RD
```

### Upload and ingestion flow

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Library page
    participant API as books.py
    participant BS as BookService
    participant DB as PostgreSQL
    participant Q as PostgreSQL job queue
    participant W as Ingestion worker
    participant DS as DataService
    participant EM as Embedding model

    U->>FE: Choose a PDF
    FE->>API: POST /books (multipart)
    API->>API: Check .pdf extension, hash bytes, save to STORAGE_DIR
    API->>BS: create_processing_book
    BS->>DB: Insert book (status processing)
    API->>DB: Insert ingestion_job (status QUEUED)
    API->>Q: Defer ingest_book(job_id)
    alt Same file already in this user's library
        BS-->>FE: 409 Conflict
    else New file
        API-->>FE: 202 Accepted (book_id, job_id, status processing)
        par Queue ingestion
            Q->>W: Deliver job_id
            W->>DB: Claim job (RUNNING) and check cancellation
            W->>DS: Load PDF, extract pages, split into chunks
            W->>DB: Store page_count and total chunk_count
            loop For each batch of EMBED_BATCH_SIZE chunks
                W->>DB: Check cancellation requested
                W->>EM: Embed chunk batch
                W->>DB: Store vectors (user_id, book_id, page) & update job timestamp
            end
            W->>DB: Set book ready and job COMPLETED
        and Frontend polling
            loop While status is processing or deleting
                FE->>API: GET /books/id
                API->>DB: Read book, latest job, and embeddings_count
                API-->>FE: BookStatusResponse (status, chunk_count, embeddings_count, job)
            end
        end
    end
```

### Queue-based ingestion & deletion flow

```mermaid
flowchart TD
    U["Client uploads PDF (POST /books)"] --> API["books.py: validate PDF & hash bytes"]
    API --> FS[("Durable STORAGE_DIR")]
    API --> DB[("PostgreSQL: book (processing) & ingestion_job (QUEUED)")]
    API --> Q[["Procrastinate Queue (PostgreSQL)"]]
    API -->|"202 Accepted (book_id, job_id)"| U

    Q -->|"deliver job_id"| W["ingest_book worker"]
    W -->|"claim job (QUEUED -> RUNNING)"| DB
    W --> C1{"Cancellation requested?"}
    C1 -->|Yes| ACK["Mark job CANCELLED"]
    C1 -->|No| SPLIT["Load PDF & split into chunks"]
    SPLIT -->|"save page_count & total chunk_count"| DB
    SPLIT --> BATCH["Embed next batch (EMBED_BATCH_SIZE = 32)"]
    BATCH -->|"write vectors to langchain_pg_embedding"| PGV[("pgvector")]
    PGV --> C2{"More batches?"}
    C2 -->|Yes| C3{"Cancellation requested?"}
    C3 -->|No| BATCH
    C3 -->|Yes| ACK
    C2 -->|No| READY["Mark book READY & job COMPLETED"]
    W -.->|"on exception"| FAIL["Mark book FAILED & job FAILED"]

    DELREQ["Client deletes book (DELETE /books/id)"] --> DAPI["books.py: mark book DELETING"]
    DAPI -->|"active job -> CANCEL_REQUESTED"| DB
    DAPI -->|"if no active job, defer immediately"| CLEANQ[["cleanup_book task"]]
    ACK -->|"enqueue cleanup"| CLEANQ
    CLEANQ --> CW["cleanup_book worker"]
    CW -->|"delete embeddings, Redis cache, PDF file, book row"| GONE["Deletion complete (404 on poll)"]
```

### Chat flow

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Chat page
    participant API as chat.py
    participant BS as BookService
    participant R as Redis
    participant AI as AI service
    participant V as pgvector
    participant L as LLM

    U->>FE: Ask a question
    FE->>API: POST /chat (query, book_id, recent messages)
    API->>BS: get_book (ownership check)
    API->>R: Look up cached answer (only if no history)
    alt Cache hit
        R-->>API: Cached answer and sources
        API-->>FE: Answer, sources, response time
    else Cache miss
        API->>AI: chat(query, user_id, book_id, history)
        opt History present
            AI->>L: Rewrite follow-up as a standalone question
        end
        AI->>V: Similarity search (top K, filter user_id and book_id)
        V-->>AI: Chunks with page metadata
        AI->>L: Answer using the retrieved context
        L-->>AI: Answer text
        AI-->>API: Answer, token cost, sources
        opt No history
            API->>R: Cache payload (TTL 1 day)
        end
        API-->>FE: Answer, sources, response time
    end
```

## Folder structure

```text
backend/
├── alembic/
│   ├── versions/
│   │   ├── 0554bcfc2af7_add_book_table.py                         # Creates the books table
│   │   ├── 208e129e898b_initial_migration_with_user_table.py      # Initial baseline Alembic revision
│   │   ├── 41c21c4fecb3_allow_nullable_book_page_count.py         # Allows nullable page_count on books
│   │   ├── 7f3c2a1b9d0e_drop_user_llm_cache_table.py              # Drops legacy user_llm_cache table
│   │   ├── 8de352645356_add_user_llm_cache_table.py               # Adds legacy user_llm_cache table
│   │   ├── b3a94ce0195f_add_oauth_identities_and_sessions.py      # Adds OAuth identity and session tables
│   │   ├── c51d7a2b94ef_add_pdf_ingestion_jobs.py                 # Adds file_path, DELETING status, and ingestion_job table
│   │   ├── d39367971af1_update_user_id_as_fk_from_user_table.py   # Adds foreign key constraints to users
│   │   └── e179b863934f_create_user_table.py                      # Creates the users table
│   ├── README                                                     # Default Alembic environment note
│   ├── env.py                                                     # Alembic migration runner and metadata config
│   └── script.py.mako                                             # Template for generating new migration files
├── docs/
│   ├── learn/
│   │   └── pdf_optimization.mermaid                               # Design diagram for queue-based ingestion
│   ├── api-reference.md                                           # Backend REST API endpoint reference
│   └── postgresql_from_wsl.MD                                     # Guide for connecting WSL2 to Windows PostgreSQL
├── src/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── __init__.py                                        # Routes package initializer
│   │   │   ├── auth.py                                            # OAuth login, provider linking, logout, and account deletion routes
│   │   │   ├── books.py                                           # Book upload, live status, listing, rename, and delete routes
│   │   │   ├── chat.py                                            # Document-grounded RAG chat endpoint
│   │   │   ├── data.py                                            # Direct PDF upload and embedding route
│   │   │   └── user.py                                            # Password registration, login, and current-user routes
│   │   ├── __init__.py                                            # API package initializer
│   │   └── main.py                                                # FastAPI app, middleware, exception handler, /health, and router setup
│   ├── core/
│   │   ├── __init__.py                                            # Core package initializer
│   │   ├── config.py                                              # FastAPI startup/shutdown lifespan and Procrastinate app pool lifecycle
│   │   ├── constants.py                                           # Pydantic settings, DB/Procrastinate connection strings, and batch config
│   │   ├── database.py                                            # SQLAlchemy engine, sessionmaker, and get_db dependency
│   │   ├── health.py                                              # Dependency health checks for database, Redis, and LLM provider
│   │   ├── jwt.py                                                 # JWT access token creation and decoding helpers
│   │   ├── jwt_utility.py                                         # Bearer JWT user authentication dependency
│   │   ├── log.py                                                 # Standard stdout logging setup and logger factory
│   │   ├── oauth_provider.py                                      # Authlib OAuth client registry for Google and GitHub
│   │   ├── oauth_utility.py                                       # Google and GitHub OAuth claim validation helpers
│   │   ├── prompts.py                                             # LangChain prompt templates for RAG contextualization and Q&A
│   │   ├── session_utility.py                                     # Cookie/bearer session auth, origin checks, and cookie helpers
│   │   ├── singleton.py                                           # Thread-safe Singleton metaclass
│   │   └── utility.py                                             # Password hashing, SHA-256 hashing, and timing helpers
│   ├── exceptions/
│   │   ├── __init__.py                                            # Exceptions package initializer
│   │   ├── base.py                                                # Base application exception with HTTP status and error code
│   │   ├── chat.py                                                # Chat query execution exception
│   │   ├── config.py                                              # Unsupported LLM provider configuration exception
│   │   ├── data.py                                                # PDF upload and ingestion exception
│   │   ├── database.py                                            # Duplicate user registration database exception
│   │   └── user.py                                                # User registration and login failure exceptions
│   ├── factory/
│   │   ├── __init__.py                                            # Provider factory resolver for OpenAI and Ollama
│   │   ├── abstract_factory.py                                    # Abstract base factory for LLM, embeddings, and vector store
│   │   ├── ollama_factory.py                                      # Ollama LLM, embeddings, and PGVector factory
│   │   └── open_ai_factory.py                                     # OpenAI LLM, embeddings, and PGVector factory
│   ├── interface/
│   │   ├── __init__.py                                            # Interface package initializer
│   │   ├── ai_service.py                                          # Abstract contract for AI query services
│   │   ├── auth_repo.py                                           # Abstract contract for OAuth identity and session persistence
│   │   ├── auth_service.py                                        # Abstract contract for OAuth auth and account deletion
│   │   ├── book_repo.py                                           # Abstract contract for book database persistence
│   │   ├── book_service.py                                        # Abstract contract for book management and ingestion
│   │   ├── data_repo.py                                           # Abstract contract for vector store document operations
│   │   ├── data_service.py                                        # Abstract contract for PDF ingestion, chunking, and embedding counts
│   │   ├── job_repo.py                                            # Abstract contract for ingestion job persistence
│   │   ├── job_service.py                                         # Abstract contract for ingestion job management
│   │   ├── user_repo.py                                           # Abstract contract for user database persistence
│   │   └── user_service.py                                        # Abstract contract for password user registration and login
│   ├── models/
│   │   ├── __init__.py                                            # Models package initializer
│   │   ├── auth.py                                                # OAuthIdentity and UserSession SQLAlchemy models
│   │   ├── base.py                                                # Shared SQLAlchemy DeclarativeBase class
│   │   ├── book.py                                                # BookUploadStatus enum and Book SQLAlchemy model
│   │   ├── job.py                                                 # JobStatus enum and IngestionJob SQLAlchemy model
│   │   └── user.py                                                # User SQLAlchemy model
│   ├── repository/
│   │   ├── auth_repo.py                                           # PostgreSQL repository for OAuth identities and sessions
│   │   ├── book_repo.py                                           # PostgreSQL repository for book records
│   │   ├── data_repo.py                                           # PGVector and psycopg repository for document embeddings
│   │   ├── job_repo.py                                            # PostgreSQL repository for ingestion job records
│   │   ├── user_repo.py                                           # PostgreSQL repository for user accounts
│   │   └── utility.py                                             # Shared SQLAlchemy commit/refresh and auth error helpers
│   ├── schema/
│   │   ├── __init__.py                                            # Schema package initializer
│   │   ├── ai.py                                                  # Pydantic schemas for chat history and chat requests
│   │   ├── book.py                                                # Pydantic schemas for book rename, job status, and live book status
│   │   ├── response.py                                            # Standardized APIResponse envelope schema
│   │   ├── token.py                                               # Pydantic schema for decoded JWT token payloads
│   │   └── user.py                                                # Pydantic schemas for user registration, login, and responses
│   ├── services/
│   │   ├── ai_utility.py                                          # RAG question contextualization and document retrieval helpers
│   │   ├── auth_service.py                                        # Business logic for OAuth sign-in, linking, and account deletion
│   │   ├── base_ai_service.py                                     # Base RAG orchestration: rewrite, retrieve, and answer for per-book chat
│   │   ├── book_service.py                                        # Book creation, listing, renaming, and cancellation-aware deletion
│   │   ├── cache_service.py                                       # Redis chat response caching and key invalidation service
│   │   ├── data_service.py                                        # PDF chunking, deduplication, embedding counting, and vector store service
│   │   ├── data_utility.py                                        # PyMuPDF text extraction and LangChain Document builder
│   │   ├── job_service.py                                         # Business logic for creating ingestion jobs
│   │   ├── local_ai_service.py                                    # Ollama-backed AI chat service implementation
│   │   ├── openai_service.py                                      # OpenAI-backed AI chat service with token cost logging
│   │   └── user_service.py                                        # Password registration and authentication service
│   ├── workers/
│   │   ├── __init__.py                                            # Workers package initializer
│   │   ├── deletion_worker.py                                     # Procrastinate task for cleaning up vectors, cache, PDFs, and rows
│   │   ├── ingestion_worker.py                                    # Procrastinate task for batch PDF chunking and embedding
│   │   ├── init_schema.py                                         # Container startup initializer for Alembic and Procrastinate schemas
│   │   ├── queue.py                                               # Shared Procrastinate App and PsycopgConnector instance
│   │   └── utility.py                                             # Sync DB state-machine helpers for ingestion and cleanup workers
│   └── __init__.py                                                # Source package initializer
├── tests/
│   ├── api/
│   │   ├── __init__.py                                            # API tests package initializer
│   │   ├── test_ai_routes.py                                      # Tests for AI query utility functions
│   │   ├── test_book_routes.py                                    # Tests for book upload, status, rename, and queue fallback handling
│   │   ├── test_chat_routes.py                                    # Tests for chat endpoint and RAG chain functions
│   │   ├── test_data_routes.py                                    # Tests for PDF upload endpoint validation and errors
│   │   ├── test_health_routes.py                                  # Tests for /health and startup dependency checks
│   │   ├── test_oauth_routes.py                                   # Tests for OAuth cookie sessions, linking, and account deletion
│   │   └── test_user_routes.py                                    # Tests for user registration, login, and /users/me routes
│   ├── core/
│   │   ├── __init__.py                                            # Core tests package initializer
│   │   ├── test_book_service.py                                   # Tests for cancellation-aware book deletion
│   │   ├── test_caching.py                                        # Tests for Redis chat caching and cache integration
│   │   ├── test_database_utility.py                               # Tests for repository and data service utilities
│   │   ├── test_job_repo.py                                       # Tests for ingestion job repository persistence
│   │   ├── test_jwt.py                                            # Tests for JWT creation, decoding, and token auth
│   │   └── test_utility.py                                        # Tests for password hashing, SHA-256, and utility helpers
│   ├── __init__.py                                                # Test package initializer
│   ├── conftest.py                                                # Pytest fixtures for SQLite test DB, FastAPI client, and auth
│   └── pytest.ini                                                 # Pytest configuration and pythonpath settings
├── .dockerignore                                                  # Files excluded from the backend Docker build context
├── .env.example                                                   # Backend environment variable template
├── .gitignore                                                     # Git ignore rules for Python and local files
├── .pre-commit-config.yaml                                        # Pre-commit hook configuration
├── .python-version                                                # Pinned Python version for uv/pyenv
├── alembic.ini                                                    # Alembic CLI and logging configuration
├── Dockerfile                                                     # Container image definition for the FastAPI backend
├── pyproject.toml                                                 # Python project metadata, dependencies, and Ruff config
├── README.Docker.md                                               # Docker Compose and image build instructions
├── README.md                                                      # Backend setup and architecture guide
├── requirements.txt                                               # Exported dependency list for pip-based workflows
└── uv.lock                                                        # Locked dependency graph used by uv and Docker builds
```
