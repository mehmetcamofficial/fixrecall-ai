# FixRecall AI

**The persistent memory for everything you own.** FixRecall AI organizes purchases, warranties, manuals, failures, repairs, and maintenance into a durable ownership history.

## Why persistent memory matters

Ownership data is fragmented across inboxes, drawers, vendor portals, and human memory. When something fails, its model, warranty, symptoms, and prior repairs should already be available. This foundation provides working asset CRUD and timelines; AI, authentication, uploads, and external integrations remain intentionally unimplemented.

## Architecture

Next.js calls a versioned FastAPI API. SQLAlchemy persists UUID-based records in CockroachDB through psycopg; Alembic owns migrations. Future workflows use S3, Textract/Lambda, Bedrock, and CockroachDB vectors. See [architecture](docs/architecture.md) and [security](docs/security.md).

## Local setup

Requires Python 3.12+, Node 20+, and Docker.

```bash
docker compose up -d cockroach
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Then run `cd frontend && npm install && cp .env.example .env.local && npm run dev`. Alternatively, `docker compose up --build` starts the stack. The local CockroachDB container is insecure and must not be used in production.

Frontend routes include `/dashboard`, `/assets`, `/assets/new`, `/assets/[id]`, `/assets/[id]/guardian`, `/memory`, and `/architecture`. Configure `NEXT_PUBLIC_API_BASE_URL` for the FastAPI origin. `NEXT_PUBLIC_DEMO_MODE=true` permits a clearly labeled curated fallback asset only when the API is unreachable; set it to `false` to show connection errors and prohibit mock fallback.

## Environment variables

Backend: `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `EMBEDDING_PROVIDER`, `REASONING_PROVIDER`, `AWS_REGION`, `BEDROCK_EMBEDDING_MODEL_ID`, `BEDROCK_REASONING_MODEL_ID`, and `S3_BUCKET_NAME`. Frontend: `NEXT_PUBLIC_API_BASE_URL`.

Use `EMBEDDING_PROVIDER=local` for deterministic development and tests. Production can use `EMBEDDING_PROVIDER=bedrock` with an embedding model that returns exactly 1,536 values; the default is `amazon.titan-embed-text-v1`. FixRecall uses boto3's default AWS credential chain—do not put long-lived AWS keys in `.env`.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness |
| GET/POST | `/api/v1/assets` | List/create assets |
| GET/PATCH | `/api/v1/assets/{asset_id}` | Read/update asset |
| GET | `/api/v1/assets/{asset_id}/memory` | Persistent memory events |
| GET | `/api/v1/assets/{asset_id}/timeline` | Reconstructed memory timeline |
| POST | `/api/v1/memory/search` | Semantic memory retrieval |
| POST | `/api/v1/assets/{asset_id}/guardian/analyze` | Evidence-grounded Guardian analysis |

## Guardian Agent

Guardian validates asset scope, retrieves structured ownership history and semantic memories, detects recurrence deterministically, applies non-negotiable safety escalation, and asks the configured reasoning provider for a constrained structured assessment. `REASONING_PROVIDER=local` is deterministic and explicitly marked as a development fallback. `bedrock` uses Bedrock Runtime's Converse API and the default AWS credential chain; mocked tests cover the adapter, but no real Bedrock reasoning invocation has been performed.

Every analysis creates a sanitized `AgentAction` audit record. Full raw questions and provider responses are not stored in the audit. An `ai_observation` memory is created only when `save_observation=true`. Any external action always requires explicit human approval; Guardian does not book service, send notifications, or execute repairs.

Requests currently use demo user `00000000-0000-4000-8000-000000000001`; this is not a production security boundary.

## Project structure

- `frontend/`: responsive Next.js UI and typed client
- `backend/`: FastAPI, SQLAlchemy, Alembic, and tests
- `database/`: CockroachDB DDL and demo seed
- `docs/`: architecture, security, and demo guidance
- `infrastructure/`, `examples/`: future deployment/integration work

## Hackathon compliance

| Capability | Status |
|---|---|
| CockroachDB persistent relational model | **Implemented** |
| CockroachDB Distributed Vector Indexing | **In progress** — vector DDL and future index SQL; retrieval is not implemented |
| CockroachDB Cloud Managed MCP Server | **Planned** |
| CockroachDB Agent Skills | **Planned**, if implemented later |
| Amazon Bedrock | **Implemented** — production embedding provider via Bedrock Runtime |
| AWS Lambda | **Planned** |
| Amazon S3 | **Planned** |
| Amazon Textract | **Planned** |

At least two CockroachDB tools and one AWS service must be completed before submission; none are falsely claimed here.

## Security principles

Least privilege, verified TLS, parameterized queries, strict validation, external secrets, auditable agent actions, human approval for consequential work, and tenant scoping.

## Roadmap

1. Add authentication and authorization.
2. Connect CockroachDB Cloud and validate vector indexing.
3. Add S3 and Textract/Lambda processing.
4. Add Bedrock-powered memory extraction on top of the implemented embedding provider.
5. Add Cloud Managed MCP, Agent Skills, observability, and deployment.

Apache-2.0 licensed.
