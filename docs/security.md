# Security

The skeleton validates input, uses parameterized ORM queries, closes sessions, configures CORS origins, and excludes secrets. Production requires verified TLS and managed secrets.

Authentication is absent. The demo user is not a security boundary. Before deployment, authenticate, derive tenant scope from the principal, enforce authorization, rate-limit writes, protect browser mutations, and audit actions.

Future AWS roles must be least-privilege and short-lived. S3 objects should be private/encrypted; uploads validated; extraction output untrusted; consequential agent actions explicitly approved.
