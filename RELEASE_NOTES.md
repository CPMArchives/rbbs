# RBBS 4.3.0 — qualification candidate

Supports 32 public forums plus PERSONAL, with immediate keys 1–9 and A–X and a
compact two-column list. Both the board and maintenance utility enforce the
33-area limit and track all 32 public reading positions.

READPOS.CCC now stores little-endian binary counters in one record per account,
with explicit version/capacity/encoding fields and reserved space. Accounts,
passwords and .MSG formats remain unchanged.

Migration is an explicit maintenance command: SYSUTLS:RBMIGR. It accepts 4.1 and
4.2 files, stages and verifies complete replacements, preserves backups and
provides SYSUTLS:RBMIGR RECOVER for an interrupted conversion. No login performs
conversion or silently initializes a missing reading file.

The migration program is a separate executable so its code does not consume
board memory. BDS C 1.60 plus DEFF15 still builds the programs at the A000h
externals base. The host installer installs all three programs without changing
board data; conversion remains a separate deliberate action.

Local functionality and migration/recovery tests passed on disposable CP/M 3
images. Direct TCP BYE/AUTH qualification remains pending because the execution
sandbox denies localhost listeners. This is not yet a published 4.3.0 release.
