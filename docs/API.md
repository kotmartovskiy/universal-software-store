# HTTP API — prototype 0.2

The prototype server listens on `127.0.0.1:8090`. It is intentionally bound to loopback only: there is no authentication or authorization yet, so it must not be exposed directly to a LAN or the internet.

All current endpoints are read-only and return JSON except the root page.

## Endpoints

### `GET /api/health`

Returns service identity and prototype schema version.

Example:

```json
{"status":"ok","project":"universal-software-store","schema":"0.2"}
```

### `GET /api/devices`

Returns device profiles from SQLite, joined with their platform records.

Each device contains:
- `id`, `vendor`, `model`;
- `cpu.architecture` and optional `cpu.family`;
- `os.family` and `os.version`;
- optional `abi`, `runtimes`, `memory_mb`, `display`, `formats`.

### `GET /api/software`

Returns software records with nested releases and packages. Package fields include format, architecture, SHA-256 metadata, provenance, redistribution status, source URL and declared compatibility requirements.

### `GET /api/catalog/software`

Alias for `/api/software`.

### `GET /`

Returns the prototype HTML page. The current page displays device profiles; software browsing is not implemented in the UI yet.

## Current limitations

- No write endpoints, package upload, download or update delivery.
- No authentication, authorization, user roles or audit log.
- No pagination, search, filters or API version negotiation.
- SHA-256 and provenance values are returned as catalog metadata; the server does not yet verify package bytes or signatures.
- The server binds to loopback. LAN access requires a separate authenticated deployment design.
- Compatibility results are not exposed through the API until the evaluator's evidence and uncertainty rules are hardened.


## Compatibility assessment (internal evaluator; not yet an HTTP endpoint)

The evaluator distinguishes `native`, `partial`, `assisted`, `unknown` and `unsupported`. These are static evidence classifications, not empirical execution guarantees.

- `native` requires exact OS version, CPU architecture and ABI evidence.
- ARM instruction-set relationships and x86-on-x64 are conditional; ABI, loader and userspace support still matter.
- A compatibility layer/emulator is considered available only when explicitly listed in the target platform's `available_tools`.
- Dependency states supplied by a future resolver are `confirmed`, `missing` or `unknown`. The current evaluator handles these states, but does not yet traverse the SQLite dependency graph.
- Wildcard/non-numeric version strings such as `3.x` are not treated as numeric versions.


## Package target platform

Each package now includes a nullable `target_platform` object. It is sourced from the package's explicit `platform_id` relationship, not inferred from the device selected for a compatibility check. The object contains platform ID, OS family/version, CPU architecture, ABI and declared runtimes. A missing target platform is represented as `null`; consumers must treat compatibility as unknown rather than assuming the selected device's OS.
