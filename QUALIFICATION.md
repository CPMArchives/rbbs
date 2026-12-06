# RBBS 4.3.0 qualification — 2026-12-07

**Status: local functional, migration/recovery, stopped-image installation and
hosted Linux direct TCP BYE/AUTH qualification passed.**

All work used disposable images. No live installation or forum content was changed.

| Group | Result |
| --- | --- |
| Board, maintenance and separate migration executable compile/link | PASS |
| All 33 choices in both board and maintenance; safe maximum | PASS |
| Two-column list fits 80×24; immediate and expert commands | PASS |
| Area 33 posting, addressed reply, reading and separation | PASS |
| Positions persist across forum changes, logout and emulator restart | PASS |
| Account creation, editing, compaction, deleted-name reuse and explicit reset | PASS |
| Private-mail sender/recipient visibility and unrelated-user exclusion | PASS |
| 4.1 seven-counter and 4.2 sixteen-counter conversions | PASS |
| Migration is explicit; startup refuses old files; cancellation changes nothing | PASS |
| Existing account/message bytes and all old counters, including high-byte names | PASS |
| All five interrupted replacement boundaries, with/without an old reading file | PASS |
| Duplicate/corrupt source rows, unknown versions/capacity/encoding/extensions | PASS |
| Existing backups preserved; repeated completed conversion is a no-op | PASS |
| Installer stages all three programs with checksums/readbacks and private backups | PASS |
| Installer refuses running/incomplete host state and never migrates data | PASS |
| Actual area 33 operation, private maintenance, logout, recovery and AUTH over TCP | PASS: hosted Linux run |

Measured BDS C 1.60/DEFF15 layout:

| Program | Last code | Externals | Last external |
| --- | --- | --- | --- |
| RBBS4.COM | 9A8Ah | A000h, 0BDDh bytes | ABDCh |
| UTIL.COM | 906Fh | A000h, 0B97h bytes | AB96h |
| MIGRATE.COM | 5BF5h | A000h, 0B97h bytes | AB96h |

The board still fits below A000h; no external-base change is needed. These
linker measurements were confirmed by the hosted rebuild; the resulting programs
also passed actual runtime checks under resident BYE/AUTH. The migration executable keeps conversion code out of
the board and ordinary maintenance image.

Evidence summaries for this build are in tests/evidence/. The previous released
4.2 evidence is explicitly archived under tests/evidence/4.2/ and does not
qualify 4.3. Transcripts and disk fixtures are under build/local-final/,
build/migration-final/ and build/install-final-02/. The definitive binaries and
source hashes are in build/candidate/BUILD.json.

The full hosted qualification passed on Linux x64 on December 7, 2026 (Taipei):
[GitHub Actions run 47671681959](https://github.com/CPMArchives/rbbs/actions/runs/47671681959).
It verified 14 functional checks, 7 migration/recovery groups, 6 installer checks
and 12 remote checks. The complete report, runtime/compiler input checksums,
source commit, binary hashes and memory maps are in tests/evidence/hosted.json.

Remote checks include posting/readback in area 33, immediate/expert commands,
caller exclusion from the migration utility and binary position file, private
migration/maintenance with BYE/AUTH resident, logout and carrier-loss recovery.
All three hosted executable hashes match the locally tested binaries exactly.

The release workflow repeats qualification for the merged main commit and only
publishes after success. Further pushes do not overwrite an existing release's
tag or assets. IP232, physical machines and a separate Windows host run are not
qualified by these tests.
