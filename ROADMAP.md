# RBBS follow-up work

## Configurable menus

Allow sysops to design menu wording and layout using editable CP/M text files.
RBBS currently compiles main, draft, forum and maintenance menu text into C;
welcome and help screens already use external .CCC files.

A first implementation should provide external menu displays with a built-in
fallback and a small, bounded set of substitutions (for example current forum).
Command dispatch, immediate keys, expert shortcuts and access checks should stay
in the program. Dynamic forum listings must continue to reflect actual areas.
Missing, malformed or oversized files must not make commands inaccessible.

Reassigning command keys and launching custom actions require a separate design.
This proposal is outside the 4.2.0 forum-capacity release.
