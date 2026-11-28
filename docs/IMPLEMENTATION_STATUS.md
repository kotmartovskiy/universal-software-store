# Implementation status

Snapshot: 2026-11-28. Active development branch: `work/phase-1-catalog-foundation`.

## Repository state

- Default branch: `main`.
- Work is isolated on `work/phase-1-catalog-foundation`; no merge or production deployment has been performed.
- The repository contains three commits on `main`: initial architecture, SQLite catalog plus basic compatibility rules, and expanded compatibility rules/dependency schema.

## Implemented

- SQLite schema: software, platforms, devices, releases, packages, compatibility, dependencies and compatibility tools.
- Catalog bootstrap and seed examples.
- Deterministic compatibility evaluator using OS family/version, CPU architecture, ABI, RAM, runtime, declared device tools and dependency-state evidence.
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
3. **Compatibility evaluator is now conservative, but remains static.** `native` requires exact OS version, architecture and ABI evidence. Missing ABI/version/tool evidence cannot produce `native`; malformed numeric version ranges are treated as uncertain. Compatibility layers are considered `assisted` only when the device profile explicitly declares the tool available.
4. **Architecture/ABI coverage remains incomplete.** ARM instruction level, endianness, 32-bit loader and userspace libraries still need richer device/package metadata. Conditional ARM and x86-on-x64 relations are not execution guarantees.
5. **Version parsing is approximate.** Numeric token extraction does not model every OS version scheme; malformed range metadata needs explicit validation.
6. **Dependency graph is not yet resolved from SQLite.** The evaluator accepts caller-supplied dependency states (`confirmed`, `missing`, `unknown`) and handles them conservatively, but graph traversal/version-constraint resolution is still outstanding.
7. **Package trust is not implemented.** SHA-256/provenance columns are metadata only until ingestion and verification code exists.
8. **Distribution is not implemented.** No package upload, local repository, client update protocol or Android store client exists.

## Next vertical slice

Complete the SQLite-backed compatibility path in bounded steps:
- resolve dependency rows for direct package and software references, including optional dependencies, version constraints and cycles;
- classify unresolved or unsupported dependency states conservatively (`unknown` rather than guessing);
- expose a read-only compatibility endpoint using the package's explicit target platform and the selected device's platform;
- add regression tests for missing target-platform metadata, dependency resolution and endpoint error handling.

Package ingestion, byte/hash verification, signatures and provenance history remain a separate trust-and-ingestion slice. Package hosting, APK auto-installation, account management and the AI layer remain deferred.


## Package target platform relationship

- Packages now have an explicit nullable `platform_id` foreign-key relationship to `platforms`; the additive migration preserves existing records.
- Software catalog responses expose the linked target platform. The selected device is never used to infer a package's operating system.
- Existing legacy packages without a target platform remain unresolved until curated; they are not silently assigned a platform.
