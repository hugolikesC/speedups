# Line endings in point cloud exports

A preview pane checks the line endings of text files before a 3D tool
imports them. Opening a different export replaces the entire buffer.
An unchanged save or a small correction also delivers a complete snapshot.

Each seed produces 56 snapshots. Forty new files contain 1,300 to 1,800
points apiece, with three tab-separated integer coordinates per point.
The writers use LF, CRLF or CR and sometimes omit the last terminator.
Six saves repeat the previous contents in a fresh bytes object. One CRLF
file stays open for ten local edits. Five change a coordinate, three paste
a short group of LF-terminated rows and two delete rows.

## Exact result

The six fields are byte length, lone LF count, CRLF count, lone CR count,
whether the buffer starts with LF and whether it ends with CR. The last
two are booleans. The empty buffer has four zeros and two false flags.
An incomplete final record contributes its bytes and any terminators
present. No newline is inferred. Arbitrary binary data is valid.

The scanner uses native byte counts and subtracts the number of CRLF
pairs from both individual counts. CRLF cannot overlap itself. Joining
nonempty pieces creates exactly one new pair when the left ends in CR
and the right begins with LF. In that case the join removes one lone CR
and one lone LF. The outer boundary flags come from the outer pieces.
Empty pieces leave the other answer intact.

For example, joining a lone CR and a lone LF in that order gives one
pair. Reversing the pieces leaves two lone terminators. The rule accounts
for every adjacent pair in the concatenation, so both groupings of three
pieces give the same result.

## Costs and checks

Scanning takes linear work with constant auxiliary space. A join uses a
fixed number of scalar operations. Entirely new exports can leave little
content to reuse. The preview counts delimiters only. It does not validate
coordinates, character encoding or the number of complete points.

Run `python3 -B check.py PATH_TO_VALIDATE_PY` with Python 3.10 or later
and the trusted validator. The independent reference classifies endings
using retained line separators. Checks compare every field and type and
exercise splits across CRLF pairs, empty pieces and truncated input.
