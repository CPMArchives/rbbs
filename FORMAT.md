# RBBS 4.2 disk formats

All numbers below are byte offsets. A CP/M record is 128 bytes. Message bodies
and USERS.CCC account-record size, field offsets and password representation
are unchanged.

## SUBJECTS.CCC

Legacy directories have one record and 2–8 total areas. Bytes 0–2 contain a
two-digit count and NUL; bytes 3–7 are spaces. Each eight-byte, space-padded
name begins at `8 * area_number`. PERSONAL is always area 1. Legacy files
remain unchanged until a forum is added.

A 4.2 directory has two records (256 bytes). Count and name offsets are the
same; bytes 3–6 contain `V42` followed by NUL, and byte 7 is a space. Area 17
occupies bytes 136–143. Count is 2–17. Names are copied to fixed slots without
writing a ninth terminator into the next slot. Both executables validate
version, complete record reads, count, PERSONAL, filename syntax and duplicates
before selection. Unknown versions and malformed files stop the program.

No forum deletion or reordering is supplied. A reading-position index continues
to mean the same area; do not rearrange names manually.

## READPOS.CCC

Record 0 starts with `RBBS42 READ1` followed by NUL; remaining header bytes are
zero. Each subsequent record has the following layout:

| Offset | Length | Contents |
| --- | --- | --- |
| 0 | 32 | Canonical uppercase account name, NUL terminated and zero padded |
| 32 + 6*i | 6 | Decimal last-read value plus NUL and zero padding, public index i=0…15 |

Index 0 is area 2; index 15 is area 17. Values are 0–32767. The format has no
record-count header; records are scanned to the physical CP/M end of file.
Names, not USERS.CCC slot numbers, identify records. Thus user compaction
requires no paired renumbering and cannot assign one user's positions to another.
Unknown headers, malformed values and I/O failures after opening stop the program.

If the file or account entry is absent, the existing seven USERS.CCC values
initialize indexes 0–6, and indexes 7–15 start at zero. The next account save
creates or appends a full record. READPOS.CCC becomes authoritative for all 16
positions. The seven legacy fields remain mirrors limited to 999, their
three-digit capacity; larger values are preserved in full in READPOS.CCC.

Reads save positions immediately on returning to the main menu; forum changes
and normal logout also save them. There is no promise of preserving a read
interrupted before that save by power failure or carrier loss.

New accounts explicitly overwrite any old same-name entry with sixteen zeros.
Marking an account deleted denies login; compacting USERS.CCC leaves its old
reading row unreferenced. Re-registering the name resets that row. The explicit
maintenance account reset also removes READPOS.CCC. Ordinary user edits retain
all positions unless a position is explicitly edited. Both files are private
board data under the same RCP/M user-area protection.
