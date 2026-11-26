# RBBS 4.2.0

RBBS now supports PERSONAL private mail plus sixteen public forums. Both the
board and maintenance utility enforce the 17-area limit. Immediate keys 1–9
select the first nine areas; A–H select areas 10–17. Expert command sequences
such as F;H and R;1 continue to work.

Existing 128-byte accounts, six-character passwords and message files are
preserved. A versioned READPOS.CCC stores all sixteen reading positions and
migrates the original seven values on first save. Account compaction and
re-registration cannot transfer another caller's reading positions. The forum
directory expands to a validated, explicitly marked two-record format when
an area is added.

The repository preserves RBBS 4.1 Edit 02 and HUMONGOUS RCP/M's existing
adaptations as separate baseline commits. Maintained C source and native SUB
files are authoritative; BDS C 1.60 plus DEFF15 rebuild both executables.
Externals move to A000h to accommodate the enlarged board.

Local CP/M, stopped-image upgrade and direct TCP BYE/AUTH checks passed on
macOS, including posting and reading in area 17, private-mail isolation,
expert shortcuts, AUTH access revocation, BYE logout and carrier-loss recovery.
Evidence summaries and binary hashes are included in tests/evidence/.

Read UPGRADE.md before upgrading. RCP/M retains executable names RBBS41.COM
and RBUTIL41.COM. Back up the complete stopped installation, including
READPOS.CCC once created; no account reset is needed. No live installation or
forum content was modified during qualification.
