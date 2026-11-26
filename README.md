# RBBS for CP/M

Maintained continuation of **RBBS 4.1 Edit 02**, by John C. Gilbert and
Frank J. Wancho. The upcoming **4.2.0** supports **16 public forums plus
PERSONAL private mail**. See [PROVENANCE.md](PROVENANCE.md) for the original
public-domain dedication and source history.

The maintained C source is in `src/`. The initial Git commits preserve the
original source and the existing HUMONGOUS RCP/M adaptations separately.
Do not edit generated `build/*/configured` copies. The obsolete UTLX 4.0-to-4.1
conversion tool is preserved in `historical/`; it is not built or supported
against 4.2 data. RBBS4.SUB and UTIL.SUB are updated for the maintained build.

## Using the board

Press F to select a forum. Keys 1–9 select areas 1–9; A–H select areas
10–17. The list shows each key and its area number. PERSONAL is area 1.
Normal menus respond immediately; expert mode retains Return and semicolon
commands, including `F;H` and `R;1`. Message entry ends with a period on a
line by itself. RCP/M continues to launch the board as `RBBS41.COM` and
maintenance as `RBUTIL41.COM`, preserving the existing BYE/AUTH admission rule.

Maintenance option 5 adds forums, up to 17 total. Names contain 1–8 letters,
digits, hyphens or underscores and must be unique. Option 4 selects an area;
option 6 edits users and all 16 reading positions. Option 3 explicitly resets
accounts and reading positions; it is never part of an upgrade.

## Build

Requires Python 3, a native z80pack cpmsim runtime, stock z80pack CP/M 3 media,
raw-image cpmtools and the author's `bdsc-all.zip` compiler distribution.
The compiler archive is not redistributed here. The reference archive SHA-256
is `bf5ab207081acb50729471fd29bf40ee63b3800e7617144e358e7533da558c0c`.

```sh
python3 build.py --compiler /path/to/bdsc-all.zip \
  --stock /path/to/z80pack --runtime /path/to/cpmsim \
  --tools /path/to/cpmtools --output build/candidate
```

The default profile is the HUMONGOUS RCP/M integration: private data in I15,
CP/M 3 clock, BYE5 RSX logout, independent password authentication and compact
immediate-key menus. `--drive 15/I:` and `--site 'Chiayi, Taiwan'` configure
those two site settings. Other compile-time options remain in `src/RBBS4.H`;
BYE5/CP/M 3 integrations are target-specific C code and must be adapted and
qualified for other hosts. The board is not claimed to be a drop-in CP/M 2.2 build.

BDS C 1.60 uses DEFF15 compatibility routines. Externals start at A000h;
CLINK's reference table is 1000h. Both RBBS4.COM and UTIL.COM are built.
BUILD.json records source, compiler and executable hashes plus memory maps.
A new output directory is required for each build.

## Upgrade and qualification

See [UPGRADE.md](UPGRADE.md) and [FORMAT.md](FORMAT.md). Build artifacts never
contain accounts or message-base data. New installations start with ordinary
legacy accounts and migrate reading positions on first save.

`tests/qualify.py` runs CP/M tests on fresh disposable disks:

```sh
python3 tests/qualify.py --stock /path/to/z80pack \
  --runtime /path/to/cpmsim --tools /path/to/cpmtools \
  --board build/candidate --output build/local-check
```

`tests/qualify_remote.py` uses disposable copies of A:/I: from an isolated
RBBS41 fixture (with TEST-CREDENTIALS.json), upgrades the executables, and
checks area 17 over TCP under BYE/AUTH. Existing J:/P: fixture images are only
linked, not written. The fixture must have empty GENERAL and TEST forums.

```sh
python3 tests/qualify_remote.py --instance /path/to/RBBS41-Test \
  --board build/candidate --tools /path/to/cpmtools --output build/remote-check
```

See [QUALIFICATION.md](QUALIFICATION.md) for actual evidence and open checks.
Configurable menu displays are tracked in [ROADMAP.md](ROADMAP.md).
