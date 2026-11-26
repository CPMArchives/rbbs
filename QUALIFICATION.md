# RBBS 4.2.0 candidate qualification — 2026-11-26

**Status: local qualification passed; remote qualification and publication pending.**
The candidate is not yet claimed ready for live deployment.

Both executables were compiled with BDS C 1.60 plus DEFF15 under stock CP/M 3.
Tests used disposable disk images; no live accounts or message base were changed.

| Check | Result |
| --- | --- |
| Board and maintenance compilation/linking | PASS |
| PERSONAL plus 16 public forums; safe maximum in utility | PASS |
| Areas 1, 9, 10, 17 selectable in both programs | PASS |
| Invalid keys/range, duplicate/invalid filenames, exact eight-byte slots | PASS |
| Area 17 posting, readback and separation | PASS |
| Normal immediate keys and expert F;A, F;H, R;1 | PASS |
| Existing account/password and seven-counter migration | PASS |
| Positions survive forum changes, logout and emulator restart | PASS |
| Per-account separation and new-account zero initialization | PASS |
| Sender/recipient visibility; unrelated ordinary user denied | PASS |
| User compaction and deleted-name reuse | PASS |
| Maintenance edits across all 16 counters, 32767 limit, overflow rejected | PASS |
| Full-width counters preserve legacy account fields and password | PASS |
| Corrupt count, version and directory truncation stop safely | PASS |
| Unknown READPOS.CCC version stops safely | PASS |
| Stopped-image upgrade preserves account, message, directory and sidecar hashes | PASS |
| Upgrade refuses running-instance lock; private backup images and binary readbacks | PASS |
| TCP area 17, BYE logout, carrier loss and AUTH revocation | BLOCKED — localhost bind denied by execution sandbox |
| GitHub repository creation/push and release publication | BLOCKED — shell network denied; browser requires sign-in |

The reference board ends code at 9433h; externals are A000h–ABBCh.
The maintenance utility ends code at 8779h; externals are A000h–AB96h.
These are linker measurements, not a substitute for resident BYE/AUTH testing.
The old 9000h external base would overlap the enlarged board and was moved.

Implementation also fixes two directly encountered safety issues: BDS C's
sizeof of a struct-member expression reports the pointer size (counter clearing
now uses the explicit 16-bit element count), and capstr now handles empty names
without walking backward before its buffer. Full-width counters live in READPOS;
legacy three-digit mirrors cannot overwrite adjacent account fields. Next-unread
selection handles a maximum counter without signed increment overflow.

Local CP/M evidence: build/qualify-final/result.json and its emulator transcripts.
Upgrade evidence: build/upgrade-check-02/result.json and RBBS42-UPGRADE.json.
Final candidate build: build/rc1/BUILD.json and compile.log. Its executable
hashes match the locally qualified build/candidate exactly.

No online repository or final release has been created by this work yet. The
source history and release-candidate archive are prepared locally. Run the
prepared TCP qualification outside the restricted execution sandbox, then
publish after it passes. IP232 and physical CP/M machines are not qualified.
