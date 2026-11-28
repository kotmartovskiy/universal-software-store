# Android collector physical validation

Date: 2026-11-28
Repository branch: `work/phase-1-catalog-foundation`

## Device and host path

- Device: Huawei P60 Pro, model identifier `MNA-LX9` (device codename `HWMNA`).
- Android release: 12; SDK: 31.
- ABI list: `arm64-v8a,armeabi-v7a,armeabi`.
- Build fingerprint: `HUAWEI/MNA-L29/HWMNA:12/HUAWEIMNA-L29/104.2.0.208C10:user/release-keys`.
- Collection path: Windows host ADB over USB, using an authorized debugging session.
- Visible Android users: owner user `0` only.

## Result

The read-only collector completed successfully and persisted the scan and device profile in an isolated SQLite database.

| Metric | Result |
| --- | ---: |
| Scan status | `complete` |
| Covered package formats | `apk` |
| Visible users | 1 (`0`) |
| Package IDs recorded | 503 |
| Package versions extracted | 503 |
| `dumpsys package` version metadata entries | 510 |
| ADB collection errors | 0 |
| Matched catalog packages | 0 |
| Unmatched observations | 503 |

The initial baseline scan (before adding Android catalog records) produced 503 unmatched observations, as expected. After adding three explicit version-exact observation-derived catalog records and rerunning the collector against a fresh isolated database, the physical run completed with 3 matched and 500 unmatched observations, with zero ambiguous results. The exact matches were `com.android.chrome` / `151.0.7922.137`, `com.openai.chatgpt` / `1.2026.216`, and `org.telegram.messenger` / `13.2.2`. This validates the end-to-end ADB → version extraction → explicit identifier lookup → inventory persistence path.

Important limitation: the three mappings were seeded from the same device observations, so this is a pipeline/round-trip validation, not independent proof of publisher identity, APK authenticity, or compatibility. The remaining 500 unmatched observations are not errors; no catalog records/mappings exist for them.

## Physical-device issue found and corrected

The first run recorded 501 package IDs while `pm list packages --user 0 -f -i` returned 503. Two legitimate Android framework identifiers, `android` and `androidhwext`, were rejected because the parser required at least one dot in every package ID. The parser now accepts one or more dot-separated segments, and a regression test covers both framework IDs. A second physical run then recorded all 503 IDs, including both framework packages.

## Validation limits

- Only one Huawei device / Android version was tested.
- Only the owner user was visible; secondary users and work profiles were not exercised.
- A complete scan means complete enumeration of packages visible to Android shell for the enumerated users, not privileged visibility into every package or profile.
- Exact catalog matching remains untested on this device because no Android APK catalog records/mappings exist yet.
- This is inventory collection only; it does not validate app execution, compatibility, signatures, or package integrity.
- The ADB serial is intentionally omitted from this public project record.
