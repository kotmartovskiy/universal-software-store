# Implementation status

Snapshot: 2026-11-28. Active development branch: `work/phase-1-catalog-foundation`.

## Implemented

- SQLite schema, additive migration, repeatable seed and read-only device/software catalog endpoints.
- Explicit nullable package-to-target-platform relationship; no OS inference from the selected device.
- Deterministic static compatibility evaluator with conservative evidence levels.
- SQLite recursive dependency resolver with optional dependency, ambiguity, cycle and conservative version-constraint handling.
- Separate catalog resolution and device installation states.
- Read-only `GET /api/compatibility?package_id=...&device_id=...` assessment endpoint.
- Assessment uses the package's explicit target platform and the selected device's own platform profile.
- Missing target platform/device profile returns `unknown`; no platform inference.
- Catalog dependency resolution is not passed to the rules engine as proof of device installation. When dependencies exist but inventory is absent, dependency evidence remains `unknown`.

## Known gaps and correctness risks

1. The UI displays device profiles only; software browsing and compatibility display are not implemented.
2. Compatibility scores remain heuristic and do not prove execution.
3. CPU/ABI coverage is incomplete, including loader and userspace-library evidence.
4. Version parsing supports numeric dotted versions only; OS-specific schemes need dedicated comparators.
5. No installed-software inventory agent exists; dependency availability on real devices remains unknown.
6. Package hash calculation/verification, signatures and provenance history are not implemented.
7. Package hosting, distribution, authentication, authorization and audit logging are not implemented.

## Next vertical slice

Add API-level integration tests for query parsing, HTTP status codes and response shape, then improve device/platform evidence quality using real device/package cases. Do not begin package ingestion or distribution until the compatibility evidence model is validated.

## Boundaries

Work remains on `work/phase-1-catalog-foundation`. No merge to `main`, release or production deployment has been performed.
