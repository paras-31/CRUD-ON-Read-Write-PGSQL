# User CRUD App (FastAPI + SQLite + HTML)

Small app with backend server + frontend UI to **add / read / update / delete users**.
It also supports an optional **avatar image** upload.

## Run

From the workspace root:

```bash
cd user-crud-app
/Users/Paras_Kamboj/eks-work/.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

Open:

- http://localhost:8000

If you get a missing dependency error for email validation, install:

```bash
/Users/Paras_Kamboj/eks-work/.venv/bin/python -m pip install email-validator
```

## Use with postgres-cascading (Kubernetes)

Your Postgres setup is in namespace `psc` with services:

- write: `postgres-write:5432`
- read: `postgres-read:5432`

This app supports Postgres via env vars:

- `DB_DRIVER=postgres`
- `PGHOST=postgres-write`
- `PGHOST_READ=postgres-read` (optional)
- `PGDATABASE/PGUSER/PGPASSWORD` (from `postgres-auth` secret)

K8s manifests are in:

- [user-crud-app/k8s/deployment.yaml](user-crud-app/k8s/deployment.yaml)
- [user-crud-app/k8s/service.yaml](user-crud-app/k8s/service.yaml)
 - [user-crud-app/k8s/ingress.yaml](user-crud-app/k8s/ingress.yaml)

You must build/push an image and replace `REPLACE_ME_IMAGE` in the Deployment.

## API

- `GET /api/users`
- `GET /api/users/{id}`
- `POST /api/users` (multipart form: `name`, `email`, optional `avatar`)
- `PUT /api/users/{id}` (multipart form: optional `name`, `email`, `avatar`)
- `DELETE /api/users/{id}`

Uploads are served from:

- `/uploads/<filename>`
