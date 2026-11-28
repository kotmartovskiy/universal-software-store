# Implementation status

Snapshot: 2026-11-28. Active development branch: `work/phase-1-catalog-foundation`.

## Implemented

- SQLite schema, additive migration, repeatable seed and read-only device/software catalog endpoints.
- Explicit nullable package-to-target-platform relationship; no OS inference from the selected device.
- Deterministic static compatibility evaluator with conservative evidence levels.
- SQLite recursive dependency resolver with optional dependency, ambiguity, cycle and conservative version-constraint handling.
- Separate catalog resolution and device installation states.
- Additive device inventory scan/item schema with per-device snapshots, exact package-ID matches, explicit package-format coverage, scan completeness and freshness handling.
- Compatibility assessment consumes latest fresh inventory evidence; absence becomes `missing` only for complete scans covering the package format. Partial, stale, failed and uncovered scans remain `unknown`.
- Android inventory collector is implemented as a host-side, read-only ADB Python CLI. It enumerates visible users and installed packages, records Android build metadata, and only matches apps through explicit application-ID/version mappings.
- Read-only `GET /api/compatibility?package_id=...&device_id=...` assessment endpoint.
- Assessment uses the package's explicit target platform and the selected device's own platform profile.
- Missing target platform/device profile returns `unknown`; no platform inference.
- Catalog dependency resolution is not passed to the rules engine as proof of device installation. When dependencies exist but inventory is absent, dependency evidence remains `unknown`.

## Known gaps and correctness risks

1. The UI displays device profiles only; software browsing and compatibility display are not implemented.
2. Compatibility scores remain heuristic and do not prove execution.
3. CPU/ABI coverage is incomplete, including loader and userspace-library evidence.
4. Version parsing supports numeric dotted versions only; OS-specific schemes need dedicated comparators.
5. Android ADB collector is not yet validated on physical devices/OEM variants. It requires an authorized debugging session; no Android-resident agent, background sync, signed device attestation or anti-tamper guarantee exists.
6. Package hash calculation/verification, signatures and provenance history are not implemented.
7. Package hosting, distribution, authentication, authorization and audit logging are not implemented.

## Next vertical slice

Run the ADB collector on physical Android devices and validate package enumeration, multi-user behavior and exact identifier mapping. Then implement collectors for other OS families. Consider signed device identity only if the threat model requires it.

## Boundaries

Work remains on `work/phase-1-catalog-foundation`. No merge to `main`, release or production deployment has been performed.
