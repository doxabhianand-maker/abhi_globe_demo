# int-tks-demo — OpenShift microservice samples

Two small, dependency-light Python microservices designed to run on a
locked-down OpenShift cluster (no integrated image registry, no PyPI access).
Both deliver their code via a `ConfigMap` onto a stock Red Hat image, so **no
custom image build or registry push is required**.

## Contents

| Path | What it is |
|------|------------|
| `app.py` | Minimal stdlib-only "hello" web service (`/`, `/healthz`). |
| `requirements.txt` / `Dockerfile` | Optional "real image" build path (needs a registry you can push to). |
| `deploy.yaml` | Deployment + Service + Route for the hello service. |
| `db-app/app.py` | DB-backed web service: HTML dashboard + JSON API, queries PostgreSQL via the bundled `psql` client (no driver / pip needed). |
| `db-app/k8s.yaml` | PostgreSQL + ConfigMap/Secret + web Deployment/Service/Route. |

## DB-backed service (`db-app/`)

A Python (stdlib `http.server`) web app that talks to PostgreSQL through the
`psql` CLI that ships in the `registry.redhat.io/rhel9/postgresql-15` image.

### Endpoints
- `GET /` — HTML dashboard (connection info + searchable items table)
- `GET /api/items` — all rows as JSON
- `GET /api/items?q=mouse` — server-side name filter
- `GET /healthz` — runs `SELECT 1` (used by readiness/liveness probes)

### Configurable DB connection
All connection details come from standard `PG*` env vars injected from config:

- `ConfigMap/db-config`: `PGHOST`, `PGPORT`, `PGDATABASE`
- `Secret/db-credentials`: `PGUSER`, `PGPASSWORD`

Point the app at any PostgreSQL by editing those and restarting:

```bash
oc edit configmap db-config
oc edit secret db-credentials
oc rollout restart deployment/int-tks-demo-web
```

## Deploy

```bash
oc new-project int-tks-demo            # or use an existing project

# DB-backed app:
oc create configmap int-tks-demo-web-src --from-file=app.py=db-app/app.py
oc apply -f db-app/k8s.yaml

# Simple hello app:
oc create configmap int-tks-demo-src --from-file=app.py=app.py
oc apply -f deploy.yaml
```

## Why no image build?

The target cluster has its internal registry disabled and app images come from a
private corporate registry that requires push credentials. To avoid that, the
code is mounted from a `ConfigMap` onto a stock, cluster-pullable Red Hat image
(`ubi9/python-311` or `rhel9/postgresql-15`). To update the app, update the
ConfigMap and restart the deployment — no rebuild required.
