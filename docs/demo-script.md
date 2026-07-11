# Demo script

1. Explain the fragmented ownership-history problem.
2. Review dashboard asset, incident, and warranty signals.
3. Add a product with warranty dates and location.
4. Open its detail page and timeline.
5. Note that documents and insights are future functionality.
6. Show CockroachDB UUIDs, indexes, `VECTOR(1536)`, and future vector-index SQL.
7. Distinguish implemented and planned work using the compliance table.
# Demo flow

1. Open `/` and introduce FixRecall as persistent memory for owned products.
2. Open `/dashboard` to show live ownership and memory metrics.
3. Choose an asset and walk through its chronological memory timeline and high-signal evidence.
4. Open Guardian, ask about a recurring symptom, and explain warranty, recurrence, safety, confidence, and source citations.
5. Open Memory Explorer and search by meaning rather than exact keywords.
6. Close on `/architecture`: CockroachDB relational memory and VECTOR(1536) are implemented; S3, Textract, authentication, recalls, and Managed MCP remain planned.

If the API is unavailable and demo mode is enabled, point out the visible demo-fallback banner. Never present fallback content as live database data.
