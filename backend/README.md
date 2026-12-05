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

The API is available at `http://localhost:5002`; interactive OpenAPI docs are at `http://localhost:5002/docs`.

## Tests

Run the backend test suite from this directory:

```powershell
uv run pytest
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
│   │   ├── d39367971af1_update_user_id_as_fk_from_user_table.py   # Adds foreign key constraints to users
│   │   └── e179b863934f_create_user_table.py                      # Creates the users table
│   ├── README                                                     # Default Alembic environment note
│   ├── env.py                                                     # Alembic migration runner and metadata config
│   └── script.py.mako                                             # Template for generating new migration files
├── docs/
│   ├── api-reference.md                                           # Backend REST API endpoint reference
│   └── postgresql_from_wsl.MD                                     # Guide for connecting WSL2 to Windows PostgreSQL
├── src/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── __init__.py                                        # Routes package initializer
│   │   │   ├── auth.py                                            # OAuth login, provider linking, logout, and account deletion routes
│   │   │   ├── books.py                                           # Book upload, listing, detail, and rename routes
│   │   │   ├── chat.py                                            # Document-grounded RAG chat endpoint
│   │   │   ├── data.py                                            # Direct PDF upload and embedding route
│   │   │   └── user.py                                            # Password registration, login, and current-user routes
│   │   ├── __init__.py                                            # API package initializer
│   │   └── main.py                                                # FastAPI app, middleware, exception handler, and router setup
│   ├── core/
│   │   ├── __init__.py                                            # Core package initializer
│   │   ├── config.py                                              # FastAPI startup/shutdown lifespan handler
│   │   ├── constants.py                                           # Pydantic settings, DB connection string, and model costs
│   │   ├── database.py                                            # SQLAlchemy engine, sessionmaker, and get_db dependency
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
│   │   ├── data_service.py                                        # Abstract contract for PDF ingestion and vector cleanup
│   │   ├── user_repo.py                                           # Abstract contract for user database persistence
│   │   └── user_service.py                                        # Abstract contract for password user registration and login
│   ├── models/
│   │   ├── __init__.py                                            # Models package initializer
│   │   ├── auth.py                                                # OAuthIdentity and UserSession SQLAlchemy models
│   │   ├── base.py                                                # Shared SQLAlchemy DeclarativeBase class
│   │   ├── book.py                                                # BookUploadStatus enum and Book SQLAlchemy model
│   │   └── user.py                                                # User SQLAlchemy model
│   ├── repository/
│   │   ├── auth_repo.py                                           # PostgreSQL repository for OAuth identities and sessions
│   │   ├── book_repo.py                                           # PostgreSQL repository for book records
│   │   ├── data_repo.py                                           # PGVector and psycopg repository for document embeddings
│   │   ├── user_repo.py                                           # PostgreSQL repository for user accounts
│   │   └── utility.py                                             # Shared SQLAlchemy commit/refresh and auth error helpers
│   ├── schema/
│   │   ├── __init__.py                                            # Schema package initializer
│   │   ├── ai.py                                                  # Pydantic schemas for chat history and chat requests
│   │   ├── book.py                                                # Pydantic schema for book rename requests
│   │   ├── response.py                                            # Standardized APIResponse envelope schema
│   │   ├── token.py                                               # Pydantic schema for decoded JWT token payloads
│   │   └── user.py                                                # Pydantic schemas for user registration, login, and responses
│   ├── services/
│   │   ├── ai_utility.py                                          # RAG question contextualization and document retrieval helpers
│   │   ├── auth_service.py                                        # Business logic for OAuth sign-in, linking, and account deletion
│   │   ├── base_ai_service.py                                     # Base RAG orchestration with Redis cache read/write
│   │   ├── book_service.py                                        # Book upload orchestration, background ingestion, and access checks
│   │   ├── cache_service.py                                       # Redis chat response caching and key invalidation service
│   │   ├── data_service.py                                        # PDF chunking, deduplication, and vector store service
│   │   ├── data_utility.py                                        # PyMuPDF text extraction and LangChain Document builder
│   │   ├── local_ai_service.py                                    # Ollama-backed AI chat service implementation
│   │   ├── openai_service.py                                      # OpenAI-backed AI chat service with token cost logging
│   │   └── user_service.py                                        # Password registration and authentication service
│   └── __init__.py                                                # Source package initializer
├── tests/
│   ├── api/
│   │   ├── __init__.py                                            # API tests package initializer
│   │   ├── test_ai_routes.py                                      # Tests for AI query utility functions
│   │   ├── test_book_routes.py                                    # Tests for book upload conflict handling
│   │   ├── test_chat_routes.py                                    # Tests for chat endpoint and RAG chain functions
│   │   ├── test_data_routes.py                                    # Tests for PDF upload endpoint validation and errors
│   │   ├── test_oauth_routes.py                                   # Tests for OAuth cookie sessions, linking, and account deletion
│   │   └── test_user_routes.py                                    # Tests for user registration, login, and /users/me routes
│   ├── core/
│   │   ├── __init__.py                                            # Core tests package initializer
│   │   ├── test_caching.py                                        # Tests for Redis chat caching and cache integration
│   │   ├── test_database_utility.py                               # Tests for repository and data service utilities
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
├── requirements.txt                                               # Exported pip dependency lock list for Docker builds
└── uv.lock                                                        # Locked dependency graph managed by uv
```
