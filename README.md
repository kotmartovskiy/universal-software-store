# Universal Software Store

Universal catalog and compatibility layer for software across computing generations: modern Android, Windows and Linux through Symbian, DOS, classic Mac, Amiga, ZX Spectrum and other historical platforms.

**Current status:** SQLite catalog prototype, deterministic compatibility rules, recursive dependency catalog resolution, device-scoped inventory evidence storage and a read-only HTTP API for catalog browsing and package/device compatibility assessment.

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

The HTTP server listens on `127.0.0.1:8090`. Read-only endpoints: `/api/devices`, `/api/software` and `/api/compatibility?package_id=<id>&device_id=<id>`.

Run tests:

```bash
python -m unittest discover -s catalog/tests -v
```

## Current boundaries

- Android inventory can be collected read-only through an authorized ADB connection; exact package matching requires an explicit application-ID/version mapping. No signed device attestation exists.
- Compatibility is static evidence classification, not a validated hardware compatibility oracle or execution guarantee.
- Software browsing/compatibility UI, package ingestion and distribution are not implemented.
- Package hashes/provenance fields are metadata; hash validation and signature verification are not implemented.
- No package upload, LAN repository or Android store client exists.

The first physical Android collector validation succeeded on a Huawei P60 Pro; see [validation details](docs/ANDROID-PHYSICAL-VALIDATION.md).

See [HTTP API](docs/API.md), [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md) and [Implementation status](docs/IMPLEMENTATION_STATUS.md).
