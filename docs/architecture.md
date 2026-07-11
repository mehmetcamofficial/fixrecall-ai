# Architecture

```text
Browser → Next.js → FastAPI routes → services → SQLAlchemy/psycopg → CockroachDB
                                  └─ future: S3, Lambda, Textract, Bedrock
```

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

The current `HashingEmbeddingProvider` is deterministic and local, keeping the persistence and retrieval pipeline operational without an external model. A future Bedrock implementation replaces the provider behind the same interface. Database access remains behind the service layer so a CockroachDB Managed MCP adapter can be added without changing route contracts.

Search uses exact cosine distance (`<=>`) today. The optional vector-index DDL remains in `backend/alembic/versions/0002_vector_index_future.sql`; enable and tune it only after representative embeddings and query-volume measurements are available.
