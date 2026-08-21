# QueryBooks – Multi-tenant RAG Backend for Intelligent PDF Querying

## Description

QueryBooks is a multi-tenant RAG-based backend designed to transform static documents (PDFs, web content) into an intelligent, searchable knowledge system.
It allows users to upload documents, generate embeddings, and interact with them using natural language queries powered by LLMs.

---

## Tech. Stack

- Python FastAPI
- PostgreSQL + pgvector 
- Docker(optional)

## Prerequisites

- Python 3.12
- PostgreSQL with the `pgvector` extension enabled
- Docker Engine for containerized deployment (optional)
- `.env` configured from `.env.example`
- OpenAI or Ollama credentials if using LLM support

### `.env` setup

1. Copy `.env.example` to `.env`.
2. Set database variables for your environment:
   - `POSTGRESQL_DB_NAME`
   - `POSTGRESQL_PORT`
   - `POSTGRESQL_HOST`
   - `POSTGRESQL_PWD`
3. Choose the LLM provider by setting `LLM_PROVIDER=openai` or `LLM_PROVIDER=ollama`.
4. For OpenAI, configure:
   - `OPENAI_API_KEY`
   - `OPENAI_MODEL`
   - `OPENAI_EMBEDDING_MODEL`
5. For Ollama, configure:
   - `OLLAMA_BASE_URL` (typically `http://localhost:11434` for local Ollama)
   - `OLLAMA_MODEL`
   - `OLLAMA_EMBEDDING_MODEL`

> The backend loads `.env` from the project root via `src/core/constants.py`.

### Database setup

```bash
psql -U postgres

CREATE DATABASE vector_db;
\c vector_db
CREATE EXTENSION IF NOT EXISTS vector;
\q
```

> If `pgvector` is not installed, download the matching installer from [github.com/pgvector/pgvector](https://github.com/pgvector/pgvector/releases) or install via Stack Builder on Windows.

---

## Run without Docker

1. Copy `.env.example` to `.env` and update database and LLM values.
   - Set `LLM_PROVIDER=openai` for OpenAI.
   - Set `LLM_PROVIDER=ollama` for Ollama and ensure `OLLAMA_BASE_URL` points to your local Ollama server.
2. Set up virtual environment and install dependencies:

```bash
uv venv
# On Windows PowerShell: .venv\Scripts\Activate.ps1
# On Unix: source .venv/bin/activate
uv sync
```

3. Apply database migrations:

```bash
alembic upgrade head
```

4. Start the server:

```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 5002 --reload
```

5. Open `http://localhost:5002`

---

## Run with Docker

1. Copy `.env.example` to `.env` and update values.
   - When using Docker Compose, set `POSTGRESQL_HOST=db`.
   - For Ollama inside Docker, keep `OLLAMA_BASE_URL=http://host.docker.internal:11434` unless your Ollama container is reachable by a different host.
2. Start services:

```bash
docker compose up --build
```

3. Access the API at `http://localhost:5002`
4. Stop services with:

```bash
docker compose down
```

---

## Architecture

```mermaid
flowchart LR
    Client([Client])

    Client -->|POST /ai/query| AI[Direct LLM Query]
    Client -->|POST /chat<br>Bearer token| Chat[RAG Chat]
    Client -->|POST /data/upload_pdf<br>Bearer token| UpPDF[Upload PDF]
    Client -->|POST /data/upload_web_content<br>Bearer token| UpWeb[Upload Web Page]

    AI --> LLM[(OpenAI)]
    Chat --> VDB[(PGVector)] & LLM
    UpPDF --> Embed[Embeddings] --> VDB
    UpWeb --> Embed
```

---

## Project Structure

```
.
├── .dockerignore
├── .env.example
├── .gitignore
├── .pre-commit-config.yaml
├── .python-version
├── Dockerfile
├── README.Docker.md
├── README.md
├── compose.yaml
├── pyproject.toml
├── requirements.txt
├── uv.lock
├── alembic/
│   ├── README
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 208e129e898b_initial_migration_with_user_table.py
│       ├── 8de352645356_add_user_llm_cache_table.py
│       ├── d39367971af1_update_user_id_as_fk_from_user_table.py
│       └── e179b863934f_create_user_table.py
├── alembic.ini
├── docs/
│   ├── api-reference.md
│   └── postgresql_from_wsl.MD
├── src/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── ai.py
│   │       ├── chat.py
│   │       ├── data.py
│   │       └── user.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── cache.py
│   │   ├── config.py
│   │   ├── constants.py
│   │   ├── database.py
│   │   ├── jwt.py
│   │   ├── jwt_utility.py
│   │   ├── log.py
│   │   ├── prompts.py
│   │   └── utility.py
│   ├── design_patterns/
│   │   └── singleton.py
│   ├── exceptions/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── database.py
│   ├── factory/
│   │   ├── __init__.py
│   │   ├── abstract_factory.py
│   │   ├── ollama_factory.py
│   │   └── open_ai_factory.py
│   ├── interface/
│   │   ├── __init__.py
│   │   ├── ai_service.py
│   │   ├── cache_repo.py
│   │   ├── cache_service.py
│   │   ├── data_repo.py
│   │   ├── data_service.py
│   │   ├── user_repo.py
│   │   └── user_service.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── cache.py
│   │   └── user.py
│   ├── repository/
│   │   ├── cache_repo.py
│   │   ├── data_repo.py
│   │   ├── user_repo.py
│   │   └── utility.py
│   ├── schema/
│   │   ├── __init__.py
│   │   ├── ai.py
│   │   ├── response.py
│   │   ├── token.py
│   │   └── user.py
│   └── services/
│       ├── ai_utility.py
│       ├── base_ai_service.py
│       ├── cache_service.py
│       ├── data_service.py
│       ├── data_utility.py
│       ├── local_ai_service.py
│       ├── openai_service.py
│       └── user_service.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── pytest.ini
│   ├── api/
│   │   ├── __init__.py
│   │   ├── test_ai_routes.py
│   │   ├── test_chat_routes.py
│   │   ├── test_data_routes.py
│   │   └── test_user_routes.py
│   └── core/
│       ├── __init__.py
│       ├── test_caching.py
│       ├── test_database_utility.py
│       ├── test_jwt.py
│       └── test_utility.py
└── .git/
```

---

For architecture diagrams, endpoint details, and database schema, see [docs/api-reference.md](docs/api-reference.md).
