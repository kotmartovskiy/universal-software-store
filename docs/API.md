# HTTP API — prototype 0.3

The prototype server listens on `127.0.0.1:8090`. It is intentionally bound to loopback only: there is no authentication or authorization yet, so it must not be exposed directly to a LAN or the internet.

All current endpoints are read-only and return JSON except the root page.

## Endpoints

### `GET /api/health`

Returns service identity and prototype schema version.

Example: `{"status":"ok","project":"universal-software-store","schema":"0.3"}`

### `GET /api/devices`

Returns device profiles from SQLite, joined with their platform records.

### `GET /api/software` and `GET /api/catalog/software`

Return software records with nested releases and packages. Each package includes its explicit nullable `target_platform`; it is never inferred from a selected device.

### `GET /`

Returns the prototype HTML page. Software browsing is not implemented in the UI yet.

## Dependency resolver (library function; not yet an HTTP endpoint)

`catalog.dependencies.resolve_package_dependencies(package_id, db_path=DB, installed_package_ids=None)` traverses package and software dependency records recursively.

The result deliberately separates:
- `catalog_state`: `resolved`, `missing`, or `unknown` based on catalog records;
- `device_state`: `confirmed`, `missing`, or `unknown`, based only on an explicitly supplied installed-package inventory.

A catalog match is not evidence that the dependency is installed. If no installed inventory is supplied, device state remains `unknown`. A supplied inventory is treated as an authoritative snapshot for the package IDs it contains.

Required missing catalog dependencies produce `missing`; optional missing dependencies are reported as `optional_missing` and do not fail the root package. Cycles, ambiguous software-to-package resolution, missing target-platform metadata, and unsupported version constraints produce `unknown`.

Supported version constraints are a single numeric comparator: `1.2`, `=1.2`, `==1.2`, `>=1.2`, `<=1.2`, `>1.2`, `<1.2`. Compound ranges, wildcards, prerelease/build metadata and platform-specific version schemes are not interpreted.

## Limitations

- No write endpoints, package upload, download or update delivery.
- No authentication, authorization, roles or audit log.
- No pagination, search, filters or API version negotiation.
- Hash/provenance fields are metadata; bytes and signatures are not verified.
- Compatibility assessment is not exposed as an HTTP endpoint yet.
- Static catalog compatibility is not an empirical execution guarantee.
