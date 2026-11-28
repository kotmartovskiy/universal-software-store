# Implementation status

Snapshot: 2026-11-28. Active development branch: `work/phase-1-catalog-foundation`.

## Repository state

- Default branch: `main`.
- Work is isolated on `work/phase-1-catalog-foundation`; no merge or production deployment has been performed.

## Implemented

- SQLite schema, additive migration, repeatable seed and read-only device/software catalog endpoints.
- Explicit nullable package-to-target-platform relationship; no OS inference from the selected device.
- Deterministic static compatibility evaluator with conservative evidence levels.
- SQLite dependency resolver for direct package and software references, recursive traversal, optional dependencies, single numeric version comparators, ambiguity and cycle handling.
- Separate catalog resolution and device installation states. Catalog presence is never treated as proof of installation.

## Dependency resolver semantics

- `catalog_state`: `resolved`, `missing`, or `unknown`.
- `device_state`: `confirmed`, `missing`, or `unknown`; it is only derived from an explicitly supplied installed-package inventory.
- Optional missing dependencies are reported as `optional_missing` and do not fail the root package.
- Unsupported version syntax, ambiguous software matches, cycles and missing target-platform metadata remain `unknown`.
- The resolver is a Python library function; no HTTP compatibility endpoint is implemented yet.

## Known gaps and correctness risks

1. The UI displays device profiles only; software browsing is not implemented.
2. Compatibility scores remain heuristic and do not prove execution.
3. CPU/ABI coverage is incomplete, including loader and userspace-library evidence.
4. Version parsing supports numeric dotted versions only; OS-specific schemes need dedicated comparators.
5. The resolver does not discover installed software itself. A future device inventory agent must provide trustworthy installation evidence.
6. Package hash calculation/verification, signatures and provenance history are not implemented.
7. Package hosting, distribution, authentication, authorization and audit logging are not implemented.

## Next vertical slice

Integrate the resolver with a read-only compatibility assessment path. The endpoint must use the package's explicit target platform and selected device platform; missing target-platform data must remain unknown. Do not feed catalog resolution as proof of device installation. Add endpoint tests before exposing it.

Package ingestion, verification, distribution and Android client remain separate work.
