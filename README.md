# QueryBooks

QueryBooks is a web app for building a personal library of PDFs and asking questions about their contents. It combines a React frontend with a FastAPI backend, PostgreSQL/pgvector for document and embedding data, Redis for chat caching, and an LLM provider for answers and embeddings.

## Features

- Register and sign in with a password, Google, or GitHub.
- Upload and manage books in a personal library.
- Ask questions about uploaded documents using retrieval-augmented generation (RAG).
- Link OAuth providers to an existing account and manage account settings.
- Delete an account and its associated books, embeddings, and cache data.

## Repository layout

The backend and frontend have their own setup guides and detailed folder structures:

- [Backend guide and folder structure](backend/README.md)
- [Frontend guide and folder structure](frontend/README.md)

## Architecture

```mermaid
flowchart LR
    User(["User browser"])
    OAuth["Google and GitHub<br/>OAuth"]
    LLM["LLM and embeddings<br/>OpenAI API or Ollama on the host"]

    subgraph Compose["Docker Compose"]
        FE["frontend<br/>React SPA served by Nginx<br/>host :5173 to container :80"]
        BE["backend<br/>FastAPI + LangChain<br/>:5002"]
        PG[("db<br/>PostgreSQL 17 + pgvector<br/>users, books, sessions, embeddings")]
        RD[("redis<br/>chat response cache")]
    end

    User -->|"load the app (static files)"| FE
    User -->|"REST calls<br/>session cookie or JWT"| BE
    User -.->|"sign-in redirects"| OAuth
    BE <-->|"OIDC / OAuth2"| OAuth
    BE -->|"SQL and vector search"| PG
    BE -->|"cache get and set"| RD
    BE -->|"chat and embeddings"| LLM
```

For component-level diagrams, see the detailed architecture guides:

- [Backend detailed architecture](backend/README.md#architecture)
- [Frontend detailed architecture](frontend/README.md#architecture)

## Technology

- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Backend:** Python, FastAPI, SQLAlchemy, LangChain
- **Data and services:** PostgreSQL with pgvector, Redis, OpenAI or Ollama
- **Authentication:** Password-based authentication and Google/GitHub OAuth

## Local development

1. Follow the [backend setup guide](backend/README.md) to configure PostgreSQL, Redis, the LLM provider, and OAuth credentials, then start the API on `http://localhost:5002`.
2. Follow the [frontend setup guide](frontend/README.md) to configure `VITE_BACKEND_URL` and start the Vite development server on `http://localhost:5173`.

The backend's interactive API documentation is available at `http://localhost:5002/docs` while the server is running.

## Configuration and security

Use the component `.env.example` files as templates and keep credentials in local `.env` files. Do not commit secrets. For OAuth, configure each provider's callback URL to match the backend redirect URI in `backend/.env`; set the frontend origin in the backend's `FE_URL`.
