# Upgrading an existing HUMONGOUS RCP/M board

4.2.0 passed local, upgrade, and direct TCP BYE/AUTH qualification.
Qualify an upgrade on a disposable copy of your installation before applying it.

1. Stop RCP/M and make a complete backup, including disk images, SYSOP.DOC and
   state/. Keep the existing RBBS executables with the backup.
2. Build both 4.2 executables from a pinned source revision. In the RCP/M
   repository, use `build_rbbs42.py` with the matching lock file.
3. With RCP/M stopped, run its `upgrade_rbbs42.py --instance PATH --board BUILD
   --tools CPMTOOLS`. The macOS/Linux updater takes the console lock, stages A:
   and I:, verifies binary hashes and reads back replacements. It checks that
   USERS.CCC, CALLERS.CCC, SUBJECTS.CCC, READPOS.CCC (if present), and every .MSG
   file have unchanged hashes, then backs up both images and installs them.
4. The executable names remain A15:RBBS41.COM and I13:RBUTIL41.COM. HELP.CCC,
   MSGHELP.CCC and SELHELP.CCC are updated in I15. BYE, AUTH, passwords, account
   initialization and the public launcher are not replaced. On Windows, perform
   the equivalent stopped-image operations with cpmtools on disposable copies;
   the Python updater requires POSIX locking and is not a Windows updater.
5. Start the board. Existing accounts authenticate normally. Their first save
   creates READPOS.CCC with the old seven positions intact. No reset is needed.
6. Add further forums using maintenance option 5. The first add writes the
   explicitly marked, two-record V42 directory. The maximum is PERSONAL plus
   sixteen public forums. Existing message files are not converted.

For a new installation, the RCP/M first-start initializer still uses the same
128-byte account record. Start with clean account/forum seed data and no
READPOS.CCC. Never use a qualification message base as release media.

Always back up READPOS.CCC with USERS.CCC and SUBJECTS.CCC. Restoring only one
can lose reading positions or revive stale named entries. Keep whole stopped
A:/I: snapshots for rollback. A prepared but unfinished RBBS42-UPGRADE.json
means an interrupted host upgrade: restore both images from its backup before
starting the installation. The updater also rolls back caught installation errors.

Do not run old 4.1 executables against a V42 directory. To downgrade, restore the
complete pre-upgrade disk-image pair; do not merely replace the executables.
