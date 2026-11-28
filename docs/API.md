# HTTP API — prototype 0.4

The prototype server listens on `127.0.0.1:8090`. It is intentionally bound to loopback only: there is no authentication or authorization yet, so it must not be exposed directly to a LAN or the internet.

All current endpoints are read-only and return JSON except the root page.

## Endpoints

### `GET /api/health`

Returns service identity and prototype schema version.

### `GET /api/devices`

Returns device profiles from SQLite, joined with their platform records.

### `GET /api/software` and `GET /api/catalog/software`

Return software records with nested releases and packages. Each package includes its explicit nullable `target_platform`; it is never inferred from a selected device.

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
