### Building and running your application

Make sure `backend/.env` is configured (copy from `backend/.env.example`), then run from the repository root:

```sh
docker compose --env-file backend/.env up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:5002

> `compose.yaml` runs `migrate` (Alembic + Procrastinate schema init), `backend`, `worker` (Procrastinate background worker), `frontend`, `db`, and `redis`, overriding `POSTGRESQL_HOST=db`, `POSTGRESQL_PORT=5432`, `REDIS_HOST=redis`, `REDIS_PORT=6379`, and `STORAGE_DIR=/app/storage` (shared via the `storage-data` volume between `backend` and `worker`).

### Building individual images

- Backend: `docker build -t querybooks-backend ./backend`
- Frontend: `docker build --build-arg VITE_BACKEND_URL=http://localhost:5002 -t querybooks-frontend ./frontend`

If your cloud uses a different CPU architecture than your development machine (e.g., Apple Silicon vs. `amd64`), pass `--platform=linux/amd64` to `docker build`.

### References

* [Docker's Python guide](https://docs.docker.com/language/python/)
