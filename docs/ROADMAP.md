# Roadmap

## Phase 0 — Bootstrap
- [x] repository and initial architecture
- [x] local HTTP prototype
- [x] example device profiles
- [x] initial compatibility data model

## Phase 1 — Catalog core
- [x] SQLite schema and software/release/package entities
- [x] OS/platform and device registry schema
- [x] provenance, redistribution and SHA-256 metadata fields
- [x] explicit package-to-target-platform relationship
- [x] initial seed dataset, additive migration and repeatable seeding
- [x] read-only device and software catalog API
- [ ] package ingestion, hash/signature verification and provenance history

## Phase 2 — Compatibility engine
- [x] initial deterministic compatibility rules
- [x] compatibility levels, score and explanation
- [x] dependency graph schema
- [x] SQLite-backed recursive catalog dependency resolution
- [x] optional dependency, ambiguity, cycle and conservative version-constraint handling
- [x] read-only package/device compatibility assessment endpoint
- [x] additive device inventory snapshot/evidence model with explicit coverage and freshness
- [x] first Android package inventory collector via read-only ADB; explicit application-ID/version mapping
- [ ] Android collector validation on physical devices and Android/OEM variants
- [ ] validated OS/CPU/ABI/runtime and emulator capability matrices
- [x] API integration tests for compatibility endpoint contract and status codes
- [ ] regression cases from real devices/packages

## Phase 3 — Distribution
- [ ] official source links and release discovery
- [ ] mirrors and archive references
- [ ] local LAN package repository
- [ ] package integrity verification during download
- [ ] access control and publication workflow

## Phase 4 — UI
- [x] initial local web shell
- [ ] software search, device selector and software/release/package pages
- [ ] compatibility explanation
- [ ] package provenance and verification status

## Phase 5 — Historical computing
- [ ] disk/tape/cartridge image metadata
- [ ] emulator adapters and historical releases
- [ ] preservation status and legal availability

## Phase 6 — AI layer
- [ ] natural-language search
- [ ] grounded compatibility explanation
- [ ] migration/replacement suggestions
- [ ] strict grounding in catalog data; no LLM-invented compatibility claims
