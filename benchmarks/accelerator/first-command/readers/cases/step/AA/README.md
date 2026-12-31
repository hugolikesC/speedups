# Whitespace in integer schedule files

Four pairs test how a reader handles compact exports, hand edits and large files.

- `tiny` fits a single field and matrix on one line. `vertical` inserts a vertical tab, which JSON forbids.
- `mixed` uses all four legal whitespace characters and writes negative zero in the state, matrix and tick count. `split` separates a minus sign from its digits with whitespace.
- `indented` uses CRLF and tabs with 16 fields and 16 matrices. `overshoot` replaces only the tick count with two raised to the power 256.
- `boundary` ends at exactly 128 KiB. Its first minus sign ends a 64 KiB block. One trailing space puts `excess` over the limit.

Run `python3 -IBS -bb check.py` to check syntax, dimensions, integer bounds, byte lengths and complete parsed values without applying any matrices.
