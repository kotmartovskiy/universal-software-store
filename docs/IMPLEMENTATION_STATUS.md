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
- Android inventory collector is implemented as a host-side, read-only ADB Python CLI. It enumerates visible users and installed packages, records Android build metadata, and only matches apps through explicit application-ID/version mappings. First physical validation succeeded on a Huawei P60 Pro (Android 12 / SDK 31): 503 package IDs, one visible user, complete scan, no ADB command errors. A real-device parser edge case for single-segment system package IDs (`android`, `androidhwext`) was fixed and covered by a regression test. Three observation-derived APK catalog records (ChatGPT, Telegram, Chrome) now exercise exact application-ID plus version matching. They are explicitly marked `device-observation` with unknown redistribution; this is not publisher provenance or binary verification. A second physical scan on the Huawei matched exactly those three records (503 total observations, 3 matched, 500 unmatched, 0 ambiguous); mappings were derived from the same observed inventory and therefore validate the pipeline, not independent authenticity.
- Read-only `GET /api/compatibility?package_id=...&device_id=...` assessment endpoint.
- Assessment uses the package's explicit target platform and the selected device's own platform profile.
- Missing target platform/device profile returns `unknown`; no platform inference.
- Catalog dependency resolution is not passed to the rules engine as proof of device installation. When dependencies exist but inventory is absent, dependency evidence remains `unknown`.

- Software publisher classification is explicit; existing records migrate to unknown rather than inferring ownership.
- Local artifact registration requires an explicit target platform and either first-party ownership or explicit redistribution permission. Content-addressed storage records SHA-256 and size; download verifies both before streaming.

## Known gaps and correctness risks

1. The UI displays device profiles only; software browsing and compatibility display are not implemented.
2. Compatibility scores remain heuristic and do not prove execution.
3. CPU/ABI coverage is incomplete, including loader and userspace-library evidence.
4. Version parsing supports numeric dotted versions only; OS-specific schemes need dedicated comparators.
5. Physical validation currently covers one Huawei P60 Pro / Android 12 configuration and its visible owner user only. Other OEMs, Android versions, work profiles and secondary users remain unverified. The collector requires an authorized debugging session; no Android-resident agent, background sync, signed device attestation or anti-tamper guarantee exists.
6. Local artifact SHA-256 and size verification are implemented for registered files; publisher signatures and provenance history are not implemented.
7. Package download is implemented, but HTTP upload, publisher authentication, authenticated LAN distribution and audit logging are not implemented.

## Next vertical slice

Register a real Receipt Vault APK as a first-party release using the local publisher CLI. Then implement the Android store client against the catalog and download contracts. Keep the service loopback-only until authenticated LAN access is implemented.

## Boundaries

Work remains on `work/phase-1-catalog-foundation`. No merge to `main`, release or production deployment has been performed.
