### Building and running your application

Make sure `backend/.env` and `frontend/.env` are configured (copy from their respective `.env.example` files), then run from the repository root:

```sh
docker compose --env-file backend/.env up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:5002

> `compose.yaml` runs `migrate` (Alembic + Procrastinate schema init), `backend`, `worker` (Procrastinate background worker), `frontend`, `db`, and `redis`, overriding `POSTGRESQL_HOST=db`, `POSTGRESQL_PORT=5432`, `REDIS_HOST=redis`, `REDIS_PORT=6379`, and `STORAGE_DIR=/app/storage` (shared via the `storage-data` volume between `backend` and `worker`).

### Building individual images

- Backend: `docker build -t querybooks-backend ./backend`
- Frontend: `docker build -t querybooks-frontend ./frontend`

The frontend Docker build reads `VITE_BACKEND_URL` from `frontend/.env`. Vite embeds this value in the generated browser assets, so it is public configuration, not a secret.

If your cloud uses a different CPU architecture than your development machine (e.g., Apple Silicon vs. `amd64`), pass `--platform=linux/amd64` to `docker build`.

### References

* [Docker's Python guide](https://docs.docker.com/language/python/)
