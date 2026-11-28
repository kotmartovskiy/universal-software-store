# Implementation status

Snapshot: 2026-11-28. Active development branch: `work/phase-1-catalog-foundation`.

## Repository state

- Default branch: `main`.
- Work is isolated on `work/phase-1-catalog-foundation`; no merge or production deployment has been performed.
- The repository contains three commits on `main`: initial architecture, SQLite catalog plus basic compatibility rules, and expanded compatibility rules/dependency schema.

## Implemented

- SQLite schema: software, platforms, devices, releases, packages, compatibility, dependencies and compatibility tools.
- Catalog bootstrap and seed examples.
- Deterministic compatibility prototype using OS family/version, CPU architecture, ABI, RAM, runtime and optional compatibility layer/emulator metadata.
- Initial unit tests for compatibility outcomes.
- The HTTP server serves device profiles and software/release/package records from SQLite through read-only endpoints.
- The web shell obtains device profiles through the SQLite-backed `/api/devices` endpoint; the software endpoint is available but not yet presented in the UI.

## Implemented on this branch

- Initialize the SQLite schema and apply the additive compatibility-graph migration through one database entry point.
- Use explicit column lists in the seed data so schema changes do not break positional inserts.
- Make seed insertion repeatable, including the compatibility sample.
- Close SQLite connections deterministically.
- Add tests for fresh schema creation, migration from the earlier schema and idempotent seeding.
- Add a Python 3.11 GitHub Actions workflow for compilation and unit tests.

The workflow is configured, but no successful CI run has yet been confirmed for this branch. The test code exists; its GitHub Actions result remains unverified.

## Known gaps and correctness risks

1. **The UI is only partially connected.** Device profiles are loaded from SQLite, but the UI does not yet browse software, releases or packages. The HTTP API is read-only.
2. **The compatibility score is heuristic.** A high score is not empirical proof that a package runs on a device.
3. **ABI and runtime uncertainty can be understated.** The current evaluator can return `native` when OS and CPU architecture match even if ABI/runtime evidence is absent. This needs a conservative evidence policy before the result is user-facing.
4. **Architecture aliases are incomplete.** CPU compatibility cannot be established from broad labels alone; ARM instruction level, endianness, ABI, loader and userspace libraries may matter.
5. **Version parsing is approximate.** Numeric token extraction does not model every OS version scheme; malformed range metadata needs explicit validation.
6. **Dependency schema is ahead of the evaluator.** Dependencies are stored but are not traversed or resolved.
7. **Package trust is not implemented.** SHA-256/provenance columns are metadata only until ingestion and verification code exists.
8. **Distribution is not implemented.** No package upload, local repository, client update protocol or Android store client exists.

## Next vertical slice

Harden the compatibility evaluator before exposing its results to users:
- do not return `native` when ABI/runtime evidence is insufficient;
- validate OS version and architecture metadata instead of guessing;
- make dependency-aware results distinguish confirmed, missing and unknown dependencies;
- add regression cases for ARM ABI/loader and x86-on-x64 edge cases.

After that, add a read-only compatibility endpoint and a provenance/hash verification path. Package hosting, APK auto-installation, account management and the AI layer remain deferred.
