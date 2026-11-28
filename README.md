# Universal Software Store

Universal catalog and compatibility layer for software across computing generations: modern Android, Windows and Linux through Symbian, DOS, classic Mac, Amiga, ZX Spectrum and other historical platforms.

**Current status:** catalog-core prototype with SQLite, repeatable seed data, deterministic static compatibility rules, recursive dependency catalog resolution and read-only HTTP catalog endpoints.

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

The HTTP server listens on `127.0.0.1:8090`. Read-only endpoints: `/api/devices` and `/api/software`.

Run tests:

```bash
python -m unittest discover -s catalog/tests -v
```

## Current boundaries

- Dependency resolution describes catalog state separately from device installation state; no installed-software inventory agent exists.
- Compatibility remains a static evidence classification, not a validated hardware compatibility oracle.
- HTTP compatibility endpoint, software browsing UI, package ingestion and distribution are not implemented.
- Package hashes/provenance fields are metadata; hash validation and signature verification are not implemented.
- No package upload, LAN repository or Android store client exists.

See [HTTP API](docs/API.md), [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md) and [Implementation status](docs/IMPLEMENTATION_STATUS.md).
