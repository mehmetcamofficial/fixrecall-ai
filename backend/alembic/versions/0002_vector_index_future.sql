-- Run only after validating CockroachDB version/feature availability and loading embeddings.
-- CockroachDB vector indexes use the prefix-column syntax shown below.
CREATE VECTOR INDEX IF NOT EXISTS memories_embedding_idx
ON memories (user_id, embedding vector_cosine_ops)
WHERE embedding IS NOT NULL;
