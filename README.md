# Universal Software Store

Universal catalog and compatibility layer for software across computing generations: modern Android, Windows and Linux through Symbian, DOS, classic Mac, Amiga, ZX Spectrum and other historical platforms.

**Current status:** early catalog-core prototype. SQLite schema, seed data, an initial deterministic compatibility evaluator and unit tests exist. The HTTP interface is still a separate read-only shell and is not yet connected to the SQLite catalog.

## Core model

`Software -> Release -> Package -> Platform/OS -> Device -> Compatibility -> Provenance/Source/Hash`

## Principles

- Local-first.
- Metadata remains useful when a binary cannot legally or technically be redistributed.
- Compatibility is a spectrum, not a boolean.
- LLMs may search and explain; deterministic compatibility rules remain authoritative.
- Every package should have provenance and integrity metadata.
- Modern and historical software share one data model.

## Run locally

Python 3.11+; no third-party packages are currently required.

From the repository root:

```bash
python -m catalog.db
python -m catalog.seed
python -m server.app
```

The catalog database is created at `catalog/store.db` (ignored by Git). The prototype HTTP server listens on `127.0.0.1:8090`; at this stage its device list is read from `data/devices.json`, not from SQLite.

Run tests:

```bash
python -m unittest discover -s catalog/tests -v
```

## Current boundaries

- SQLite schema and seed/bootstrap are being hardened; the database is not yet exposed through the HTTP API.
- Compatibility rules are an initial heuristic, not a validated hardware compatibility oracle.
- Dependency records are modeled, but the evaluator does not yet resolve dependency graphs.
- Package hashes/provenance fields exist in the schema; package ingestion, signature verification and hash validation are not implemented.
- No package upload, APK publication, LAN package repository or Android store client exists yet.

See [Architecture](docs/ARCHITECTURE.md), [Roadmap](docs/ROADMAP.md) and [Implementation status](docs/IMPLEMENTATION_STATUS.md).

The project code is MIT licensed. Software binaries, trademarks and historical packages remain subject to their respective rights.
