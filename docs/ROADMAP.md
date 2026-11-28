# Roadmap

## Phase 0 — Bootstrap
- [x] repository and initial architecture
- [x] local HTTP prototype
- [x] example device profiles
- [x] initial compatibility data model

## Phase 1 — Catalog core
- [x] SQLite schema for software, platforms, devices, releases, packages and compatibility
- [x] software/release/package entities
- [x] OS/platform and device registry schema
- [x] package provenance, redistribution and SHA-256 fields
- [x] explicit package-to-target-platform relationship
- [x] initial seed dataset
- [x] schema initialization and additive compatibility-graph migration
- [x] repeatable seed operation
- [ ] package ingestion API
- [ ] package hash calculation and verification
- [ ] source/signature verification and provenance history
- [x] read-only device and software catalog API backed by SQLite

## Phase 2 — Compatibility engine
- [x] initial deterministic compatibility rules
- [x] compatibility levels, score and explanation
- [x] dependency graph schema
- [ ] dependency-aware compatibility evaluation
- [ ] validated OS/CPU/ABI/runtime compatibility matrix
- [ ] emulator/VM capability matrix and evidence sources
- [ ] regression tests using real device/package cases

## Phase 3 — Distribution
- [ ] official source links and release discovery
- [ ] mirrors and archive references
- [ ] local LAN package repository
- [ ] package integrity verification during download
- [ ] access control and publication workflow

## Phase 4 — UI
- [x] initial local web shell
- [ ] search
- [ ] device selector
- [ ] software/release/package pages
- [ ] compatibility explanation
- [ ] package provenance and verification status

## Phase 5 — Historical computing
- [ ] disk/tape/cartridge image metadata
- [ ] emulator adapters
- [ ] historical releases
- [ ] preservation status and legal availability

## Phase 6 — AI layer
- [ ] natural-language search
- [ ] grounded compatibility explanation
- [ ] migration/replacement suggestions
- [ ] strict grounding in catalog data; no LLM-invented compatibility claims
