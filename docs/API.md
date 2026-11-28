# HTTP API — prototype 0.4

The prototype server listens on `127.0.0.1:8090`. It remains loopback-only because authentication and authorization are not implemented; do not expose it directly to a LAN or the internet.

All current endpoints are read-only and return JSON except the root page.

## Endpoints

### `GET /api/health`

Returns service identity and prototype schema version.

### `GET /api/devices`

Returns device profiles from SQLite, joined with their platform records.

### `GET /api/software` and `GET /api/catalog/software`

Return software records with nested releases and packages. Each package includes its explicit nullable `target_platform`; it is never inferred from a selected device. Software includes explicit `publisher_kind`; packages expose optional artifact metadata after local registration. Software includes explicit `publisher_kind`; packages expose optional artifact metadata after local registration.

### `GET /api/compatibility?package_id=<id>&device_id=<id>`

Returns a static assessment for one catalog package and one device profile.

Example response shape:

```json
{
  "package_id": "demo-notepad-sis",
  "device_id": "nokia-n73",
  "target_platform_id": "symbian-9.1",
  "device_platform_id": "symbian-9.1",
  "compatibility": {
    "level": "partial",
    "score": 82,
    "reason": "device OS is inside declared package range; CPU architecture exact; package ABI is unspecified"
  },
  "dependency_resolution": {
    "catalog_state": "resolved",
    "device_state": "unknown"
  }
}
```

The exact score and reason depend on catalog metadata. The endpoint does not claim that a package is installed or has been executed.

- Missing `package_id` or `device_id`: HTTP 400.
- Unknown package or device: HTTP 404.
- Missing explicit package target platform or device platform profile: HTTP 200 with compatibility level `unknown`; no platform is inferred.
- Dependency installation state is derived from the latest fresh device inventory scan. If there is no qualifying scan or its coverage is incomplete, the rules engine receives `unknown`, never an assumed `missing` or `confirmed`.

### GET /api/packages/{package_id}/download

Streams a locally registered artifact after rechecking SHA-256 and size. Missing artifacts return 404; integrity mismatch returns 409. The API does not expose server filesystem paths.

Artifacts are registered only by trusted local code with catalog.artifacts.register_package_artifact(package_id, source_path). Publication requires an explicit package target platform. First-party software may publish its own build; third-party software requires explicit redistribution permission (allowed, permitted or redistributable). Unknown redistribution is not permission. APK records require an .apk file. Bytes are stored content-addressed under USS_ARTIFACT_ROOT (default var/artifacts).

The hash verifies integrity against the local registration record, not publisher identity, signature or binary safety. No HTTP upload endpoint or publisher authentication exists.

### GET /api/packages/{package_id}/download

Streams a locally registered artifact after rechecking SHA-256 and size. Missing artifacts return 404; integrity mismatch returns 409. The API does not expose server filesystem paths.

Artifacts are registered only by trusted local code with catalog.artifacts.register_package_artifact(package_id, source_path). Publication requires an explicit package target platform. First-party software may publish its own build; third-party software requires explicit redistribution permission (allowed, permitted or redistributable). Unknown redistribution is not permission. APK records require an .apk file. Bytes are stored content-addressed under USS_ARTIFACT_ROOT (default var/artifacts).

The hash verifies integrity against the local registration record, not publisher identity, signature or binary safety. No HTTP upload endpoint or publisher authentication exists.

## Dependency resolver

`catalog.dependencies.resolve_package_dependencies(package_id, db_path=DB, installed_package_ids=None)` traverses package and software dependency records recursively.

The result separates `catalog_state` (`resolved`, `missing`, `unknown`) from `device_state` (`confirmed`, `missing`, `unknown`). A catalog match is not evidence that a dependency is installed. Required missing catalog dependencies produce `missing`; optional missing dependencies are reported as `optional_missing` and do not fail the root package. Cycles, ambiguous software-to-package resolution, missing target-platform metadata, and unsupported version constraints produce `unknown`.

Supported version constraints are a single numeric comparator: `1.2`, `=1.2`, `==1.2`, `>=1.2`, `<=1.2`, `>1.2`, `<1.2`. Compound ranges, wildcards, prerelease/build metadata and platform-specific version schemes are not interpreted.

## Security and limitations

- The service is loopback-only and has no authentication or authorization.
- No write endpoints, package upload, download or update delivery.
- No pagination, search, filters or API version negotiation.
- Hash/provenance fields are metadata; bytes and signatures are not verified.
- Compatibility is static evidence classification, not an empirical execution guarantee.
- Device runtime/tool data is only as reliable as the catalog/device profile supplied.

## Device inventory evidence (library ingestion; no HTTP write endpoint)

The additive `inventory_scans` and `inventory_items` tables store device-scoped observations. The prototype does not expose a network write endpoint or ship a device collector. Trusted local code can use `catalog.inventory.record_inventory_scan(...)`.

A scan has status `complete`, `partial` or `failed`, and an explicit list of covered package formats. An item counts as installation evidence only when it has an exact catalog `package_id` match and `match_status="matched"`. Unmatched and ambiguous observations do not confirm a catalog package.

The assessment uses the latest scan for the selected device. Evidence older than 30 days is stale by default. A fresh exact match in a complete or partial scan yields `confirmed`. Absence yields `missing` only when the scan is fresh, marked `complete`, and its declared coverage includes that package format. Absence from a partial, failed, stale, or out-of-coverage scan remains `unknown`.

The compatibility response includes `inventory_evidence`, with scan identity, timestamp, source, status, coverage and per-package states. The dependency resolver consumes those per-package states; catalog presence alone is never treated as installation proof.

This evidence is only as trustworthy as the collector and its coverage declaration. There is no cryptographic device identity, signed attestation, package-manager adapter, or anti-tamper guarantee.


## Android inventory collector (ADB, read-only)

The first platform collector is a host-side Python CLI; no application is installed on Android. Requirements: Python 3.11+, Android Platform Tools on the host, USB debugging enabled, and an ADB host key authorized on the phone. Confirm the connection with `adb devices`.

Run from the repository root:

```bash
python -m catalog.android_collector --device-id my-android-phone --serial <adb-serial>
```

The collector reads build properties, enumerates Android users using `pm list users`, enumerates packages for each visible user using `pm list packages`, and extracts version names from `dumpsys package`. It performs no install, uninstall, launch, enable/disable, or settings changes. It creates or updates the catalog device/platform profile using the supplied stable device ID. If that ID already belongs to a non-Android platform, collection stops.

Package matching requires an explicit row in `package_identifiers`, namespace `android.application_id`, with the Android application ID and (where known) exact version name. There is no matching by display name. Multiple catalog targets are ambiguous; unmapped applications remain unmatched. A complete scan covers `apk` only if package enumeration succeeds for every enumerated Android user. If any user enumeration fails, the scan is partial and absence remains unknown.

The repeatable seed includes three observation-derived Android APK catalog records (ChatGPT, Telegram and Chrome) from the first Huawei P60 Pro test. Their release versions and application IDs are explicit and version-exact. They are marked `observed` / `device-observation`, with redistribution `unknown`; no APK bytes, hashes, signatures, official release provenance or redistribution rights are asserted. Their Android 12 / SDK 31 / arm64 target describes the observed environment, not a general minimum/maximum compatibility claim. These records exercise exact collector-to-catalog matching; they are not independently verified publisher releases. A second physical run on the same device matched all three seeded records and left 500 other observed packages unmatched, with no ambiguous results. Because the records were derived from the same observation set, this confirms pipeline behavior rather than independent package authenticity.

Example mapping:

```python
from catalog.identifiers import register_package_identifier, ANDROID_APPLICATION_ID

register_package_identifier(
    package_id="catalog-package-id",
    namespace=ANDROID_APPLICATION_ID,
    external_id="com.example.application",
    version="1.2.3",
)
```

This is a host-side ADB prototype, not an Android-resident agent or background sync service. The build fingerprint and ADB serial are descriptive metadata, not cryptographic device authentication. Completeness is limited to packages visible to Android's shell package manager for the users it enumerates; OEM-specific behavior and hidden profiles require broader physical-device validation. The first physical validation on a Huawei P60 Pro (Android 12 / SDK 31) collected 503 package IDs for the single visible owner user without command errors; see [Android physical validation](ANDROID-PHYSICAL-VALIDATION.md).
