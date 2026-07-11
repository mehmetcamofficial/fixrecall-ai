# Security

The skeleton validates input, uses parameterized ORM queries, closes sessions, configures CORS origins, and excludes secrets. Production requires verified TLS and managed secrets.

Authentication is absent. The demo user is not a security boundary. Before deployment, authenticate, derive tenant scope from the principal, enforce authorization, rate-limit writes, protect browser mutations, and audit actions.

Guardian scopes every lookup to the active user and returns the same 404 for missing or out-of-scope assets. Bedrock receives only a constrained evidence package; database credentials, tenant IDs, unrelated user data, and raw metadata are excluded. Audit records store question length and a truncated output summary rather than the full question or provider response. External actions are proposals only and always require explicit human approval.

Guardian safety rules override model output for smoke, sparks, burning smells, leaks, exposed wiring, battery swelling, high voltage, overheating, and water near energized equipment. The service does not provide definitive diagnoses or instructions to open hazardous equipment.

Future AWS roles must be least-privilege and short-lived. S3 objects should be private/encrypted; uploads validated; extraction output untrusted; consequential agent actions explicitly approved.
