# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |

## Reporting a vulnerability

Please report security issues privately rather than in a public issue. Use
GitHub's private vulnerability reporting for this repository if available,
or contact the maintainer through the repository owner's GitHub profile.
Include a minimal reproduction with synthetic SQL only — never attach a real
production dump, credentials, or customer data.

You can expect an acknowledgement and, once a fix is ready, a release note
describing the issue in general terms.

## Security model

database-schema-reconstructor is a static, offline analyzer:

- **SQL is never executed.** Input files are parsed as text. There is no
  code path that runs input statements against a database.
- **SQLite files are opened read-only** (`mode=ro`), so inspection cannot
  modify the database file.
- **No network access and no credentials.** The tool does not connect to
  databases, call APIs, or collect telemetry. Schema files stay on the
  machine where you run it.
- **Minimal dependency surface.** The only runtime dependency is SQLGlot
  (MIT). Everything else is the Python standard library.

## Handling sensitive schemas

A schema dump can itself be sensitive: table and column names, comments,
defaults, and check constraints reveal system design, and comments or
defaults occasionally contain credentials or internal URLs. Treat generated
diagrams, dictionaries, and reports with the same care as the source dump.
Before sharing output, check comments and defaults for secrets and redact
them. Do not upload production dumps to third-party diagram or AI services
just to document them; this tool exists so you do not have to.

## Out of scope

The tool does not validate that a schema is secure (for example, it does not
audit grants, row-level security policies, or password storage). Quality
findings are structural observations with stated evidence, not a security
audit.
