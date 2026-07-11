# Architecture

```text
Browser → Next.js → FastAPI routes → services → SQLAlchemy/psycopg → CockroachDB
                                  └─ future: S3, Lambda, Textract, Bedrock
```

The Next.js App Router frontend provides dashboard, asset inventory/detail, Guardian workspace, Memory Explorer, and architecture views. It uses `NEXT_PUBLIC_API_BASE_URL` through a centralized typed client with timeouts and structured errors. `NEXT_PUBLIC_DEMO_MODE=true` allows only a visibly labeled curated fallback when the backend is unreachable; production mode never substitutes mock data.

Routes validate data; services own transaction boundaries and retry CockroachDB serialization failures (`SQLSTATE 40001`) only for safe operations. Sessions are request-scoped and closed.

UUID keys avoid centralized sequences, timezone-aware timestamps preserve chronology, and indexes serve tenant/timeline paths.

## Memory Engine

`memories` is the canonical, append-oriented event timeline for every asset. Asset changes, incidents, repairs, documents, warranty events, and AI observations use a common event envelope with provenance, event time, metadata, importance, confidence, and a `VECTOR(1536)` embedding. Domain writers call `MemoryService.store_memory` after their source record succeeds.

```text
domain event → Memory Service → EmbeddingProvider → CockroachDB memories
                         ├─ timeline reconstruction
                         ├─ deterministic importance/confidence scoring
                         └─ cosine semantic retrieval
```

`EmbeddingProvider` has two configured adapters:

- `local`: deterministic hashing for development and tests; it never accesses AWS.
- `bedrock`: Amazon Bedrock Runtime through boto3, using the default AWS credential chain, explicit connection/read timeouts, and bounded exponential retry for transient failures.

Provider selection uses `EMBEDDING_PROVIDER=local|bedrock`. The default Bedrock model is Amazon Titan Embeddings G1 Text (`amazon.titan-embed-text-v1`), whose response is expected to contain exactly 1,536 values. A dimension mismatch is a configuration error; vectors are never truncated or padded. Only the text selected for embedding is sent to Bedrock—memory metadata, tenant identifiers, asset identifiers, and database credentials are excluded from the model request.

Database access remains behind the service layer so a CockroachDB Managed MCP adapter can be added without changing route contracts.

Search uses exact cosine distance (`<=>`) today. The optional vector-index DDL remains in `backend/alembic/versions/0002_vector_index_future.sql`; enable and tune it only after representative embeddings and query-volume measurements are available.

## Guardian Agent

```text
scoped asset + question
  → asset/timeline/incidents/repairs/documents
  → Memory Service semantic search
  → deterministic recurrence + safety rules
  → constrained evidence package
  → LocalReasoningProvider | BedrockReasoningProvider
  → typed response + AgentAction audit
  → optional sanitized ai_observation memory
```

Recurrence requires structured support: repeated incident category/title, multiple unresolved incidents, an unsuccessful repair, or multiple high-similarity incident/repair memories. Model output cannot independently declare recurrence. Electrical, smoke, burning, leak, swelling, overheating, and water/electricity signals override provider output with stop-use and qualified-professional guidance.

The Bedrock adapter uses the model-independent Converse transport and validates returned text against the `ReasoningResult` schema. Only the question and constrained evidence are sent. Provider errors are sanitized, transient failures use bounded retry, and local tests never access AWS.
