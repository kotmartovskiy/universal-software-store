# Universal Software Store

Universal catalog and compatibility layer for software across computing generations: modern Android, Windows and Linux through Symbian, DOS, classic Mac, Amiga, ZX Spectrum and other historical platforms.

**Current status:** SQLite catalog prototype, deterministic compatibility rules, device inventory evidence, read-only catalog API, explicit publisher classification and local artifact registration/download with SHA-256 verification.

## Core model

`Software -> Release -> Package -> Target Platform -> Device -> Compatibility -> Provenance/Source/Hash`

## Principles

- Local-first.
- Metadata remains useful when a binary cannot legally or technically be redistributed.
- Compatibility is a spectrum, not a boolean.
- LLMs may search and explain; deterministic compatibility rules remain authoritative.
- Every package should have provenance and integrity metadata.
- Modern and historical software share one data model.

## Run locally

Python 3.11+; no third-party packages are currently required.

```bash
python -m catalog.db
python -m catalog.seed
python -m server.app
```

The HTTP server listens on `127.0.0.1:8090`. Catalog and compatibility endpoints are read-only; registered package files are served through `GET /api/packages/{package_id}/download`.

Run tests:

```bash
python -m unittest discover -s catalog/tests -v
```

## Local package publication

Trusted local code can register package bytes using catalog.artifacts.register_package_artifact(package_id, source_path). Registration requires an explicit target platform and either first-party ownership or explicit redistribution permission. Bytes are stored content-addressed; SHA-256 and size are rechecked before download. No HTTP upload endpoint exists, and the server remains loopback-only until authentication is implemented. A local CLI is provided by `python -m catalog.publish_artifact`.

## Current boundaries

- Android inventory can be collected read-only through an authorized ADB connection; exact package matching requires an explicit application-ID/version mapping. No signed device attestation exists.
- Compatibility is static evidence classification, not a validated hardware compatibility oracle or execution guarantee.
- Android store client, publisher CLI, authenticated LAN distribution and automatic updates are not implemented.
- Local artifact hashes and sizes are verified against the registration record; publisher signatures and provenance attestation are not implemented.
- No HTTP upload, authenticated LAN repository, Android store client or automatic update workflow exists.

The first physical Android collector validation succeeded on a Huawei P60 Pro; see [validation details](docs/ANDROID-PHYSICAL-VALIDATION.md).

See [HTTP API](docs/API.md), [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md) and [Implementation status](docs/IMPLEMENTATION_STATUS.md).
