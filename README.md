# RBBS for CP/M

Maintained continuation of RBBS 4.1 Edit 02 by John C. Gilbert and Frank J.
Wancho. **RBBS 4.3.0 is in qualification**, expanding capacity to **32 public
forums plus PERSONAL**. Version 4.2.0 remains the published release until the
remaining direct TCP BYE/AUTH check passes.

Source lives in `src/`. Git history preserves upstream 4.1.02, the HUMONGOUS
RCP/M adaptations, and the released 4.2.0. The historical UTLX converter is not
supported against current data. See [PROVENANCE.md](PROVENANCE.md).

## Use

F lists forums in two columns. Immediate keys 1–9 select areas 1–9; A–X select
areas 10–33. PERSONAL stays area 1. Expert mode retains Return and semicolon
commands, including `F;X` and `R;1`. Finish message text with a period on its own
line. Maintenance can create 33 total areas and edit all 32 reading positions.

Migration is an **explicit sysop maintenance command**, never part of login:

```
SYSUTLS:RBMIGR
SYSUTLS:RBMIGR RECOVER
```

The first converts 4.1/4.2 files after confirmation. RECOVER rolls back an
interrupted conversion. Normal board and maintenance startup refuse unmigrated
files and an incomplete migration marker. See [UPGRADE.md](UPGRADE.md) before
using either command.

## Build

Requires Python 3, native z80pack cpmsim, stock CP/M 3 media, raw-image cpmtools,
and the author's `bdsc-all.zip`. The reference compiler archive SHA-256 is
`bf5ab207081acb50729471fd29bf40ee63b3800e7617144e358e7533da558c0c`.
The compiler distribution is not included.

```sh
python3 build.py --compiler /path/to/bdsc-all.zip \
  --stock /path/to/z80pack --runtime /path/to/cpmsim \
  --tools /path/to/cpmtools --output build/candidate
```

Builds RBBS4.COM, UTIL.COM and MIGRATE.COM using BDS C 1.60 plus DEFF15, with
externals at A000h and CLINK's reference table at 1000h. The migration program
is separate so its conversion code does not occupy board memory. Native SUB
scripts are also supplied. Generated build copies are not authoritative source.

Defaults target HUMONGOUS RCP/M: I15 private data, CP/M 3 clock, BYE5 RSX logout,
independent passwords, and immediate-key menus. `--drive 15/I:` and
`--site 'Chiayi, Taiwan'` override those site settings. This is not a qualified
CP/M 2.2 or generic modem-host build. Other profiles need their own adaptation.

## Qualification and installation

```sh
python3 tests/qualify.py --stock /path/to/z80pack \
  --runtime /path/to/cpmsim --tools /path/to/cpmtools \
  --board build/candidate --output build/local-check
python3 tests/migration43.py --stock /path/to/z80pack \
  --runtime /path/to/cpmsim --tools /path/to/cpmtools \
  --board build/candidate --output build/migration-check
python3 tests/qualify_remote.py --instance /path/to/RBBS41-Test \
  --stock /path/to/z80pack --tools /path/to/cpmtools \
  --board build/candidate --output build/remote-check
```

All checks use disposable images. The remote fixture needs an empty GENERAL
forum, the existing BYE/AUTH setup and TEST-CREDENTIALS.json. Its A:/I: images
are copied; J:/P: test library images are linked and are not written. The remote
check explicitly runs RBMIGR offline before checking the board under BYE/AUTH.

After qualification, `install_rcpm.py` can install the three executables and
help into a stopped macOS/Linux RCP/M installation, preserving and backing up
its disk images. It does **not** migrate files; the sysop must run RBMIGR.
For admission compatibility, the board remains A15:RBBS41.COM, maintenance
I13:RBUTIL41.COM, and migration I13:RBMIGR.COM. Broader executable renaming is
not included in this change.

See [FORMAT.md](FORMAT.md), [QUALIFICATION.md](QUALIFICATION.md) and
[ROADMAP.md](ROADMAP.md). Configurable menu displays remain follow-up work.
