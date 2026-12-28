# Decimal readings

A staging file receives signed readings, one per LF-terminated line. An editor
can correct a digit, fix a damaged transmission or move rows into a different
batch. The answer after each change is `(state, errors)`. The state describes
the open line and the score counts fields already known to be invalid.

Run `python3 -B check.py` in this directory with Python 3.10 or later. Here is
a small example using the same tables.

```python
from workload import cases, special

_, transitions, costs, _ = cases(1)["decimal-readings"]
editor = special(b"2\n-\n3.", transitions, costs)
assert editor.value() == (3, 1)
assert editor.replace(3, 3, b"7") == (3, 0)
assert editor.replace(7, 7, b"5") == (4, 0)
assert editor.replace(1, 2, b"") == (4, 1)
```

The first edit repairs a bare sign. The last joins two numbers into the
invalid field `2-7`.

## Grammar and scoring

A complete field matches `[+-]?[0-9]+(\.[0-9]+)?` in ASCII. Leading zeroes
are fine. A decimal point requires digits on both sides. LF alone separates
fields. CR, spaces, exponents, and non-ASCII bytes cause damage.

| State | Open field | Charge when LF arrives |
| ---: | --- | ---: |
| 0 | Empty | 1 |
| 1 | Sign only | 1 |
| 2 | Integer | 0 |
| 3 | Decimal point awaiting a digit | 1 |
| 4 | Fraction with digits | 0 |
| 5 | Already damaged | 0 |

The first impossible byte adds one and enters state 5. Further bytes on that
line carry no extra charge. Every LF resets the state to 0. End of input
does nothing, so an empty file gives `(0, 0)`, a lone sign gives `(1, 0)`,
and a lone LF gives `(0, 1)`. A bad open line already contributes one.

## Specialist

Every digit has the same transition and charge from any given state. Both
signs also agree. The editor stores a bytearray with digits mapped to `0`
and signs to `+`. Translation preserves offsets and commutes with splicing.
An equal-width edit that preserves this representation skips the grammar
check. Translating and comparing still take time linear in the patch size.

For every other edit, the affected region starts just after the preceding
LF or at zero. It ends just after the first surviving LF at or beyond the
removed interval, or at the end of the file. The prefix leaves the parser
at state 0. Including the surviving LF accounts for any unfinished field
and ensures the unchanged suffix still starts in state 0. Without that LF
the rescanned region supplies the new final state.

The editor subtracts the old region's error count and adds the new one.
Nonnegative charges let it skip the old scan when the file is clean.
For a whole-file region the old count is already known. A line-anchored
regular expression finds one match per invalid closed field, including
empty fields. A separate full match distinguishes open integers, pending
points, fractions and damage.

Construction and storage are linear in file length. Reads take constant
time. For each update the work scales with patch length, the old and new
affected regions and any storage moved by the bytearray. The closed-field
regex attempts a number only at a line start. The literal point separates
the two digit runs, keeping the scan linear even on invalid fields.
A giant line or a size change near the front can still cost linear time.
The editor keeps only the current shape and answer. It specializes for
these exact tables and cannot recover the original magnitudes.

## Generated stream and checks

`cases(seed)` starts with 8,192 closed readings and one open fraction.
Its 92 edits include eight cut-and-paste moves, repairs to two simultaneous
faults, and a tail that arrives in pieces. All six final states occur.
Of the 93 versions, 61 have zero errors, 24 have one and 8 have two.
Twelve of the zero-error versions end with a sign or a pending point.

The checks compare every edit with a fresh table walk, check each state
on all 256 bytes against a separate field parser and cover short exhaustive
splices, long lines, binary data and interleaved editors.
