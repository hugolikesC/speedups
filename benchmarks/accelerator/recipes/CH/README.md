# Publishing a futsal league fixture board

Each refresh brings a complete seven-week export. The public board needs one
notice per fixture in file order. A final score takes precedence. Otherwise a
pending court booking hides the kickoff, and an open booking shows the time
and court name. Two fixtures can refer to the same court on different days.

The local stream follows one weekend as scores arrive, bookings change and
games move to Sunday. The turnover stream advances the window by a week at
each refresh. Many fixtures still exist but move to different row numbers.
Both streams use synthetic round-robin draws.

## Input and output

A nonempty stream contains LF-terminated ASCII byte snapshots. The first line
is a decimal court count. The next lines give each court's status and name in
zero-based court order. Remaining lines give the pairing, final score or dash,
court index and kickoff. A vertical bar separates fields. There is no escaping.
Court and fixture counts stay fixed within a stream, and all court references
are valid. For example, a complete export could be

```text
2
open|Hall 1
pending|Hall 2
A01 v A02|-|0|W03 Sat 12:00
A03 v A04|4-2|1|W03 Sat 13:00
```

Its notices are `A01 v A02 W03 Sat 12:00 at Hall 1` and
`A03 v A04 final 4-2`. Each answer is a tuple of byte strings. The outer
tuple preserves every refresh.

## From bytes to queries

The direct version splits each snapshot into rows and looks up the available
court names. The integrated version lets the document reducer reuse unchanged
regions. A fragment keeps its head, the fields of all rows enclosed by line
breaks, and its tail. A missing tail means there was no line break. Joining
two fragments either extends a partial row or completes exactly one row at
the join. On a full export the head is the count and the tail is empty.

The first field tuple initializes the queries. Later tuples supply only the
field replacements found by comparing corresponding positions. Each court
query reads its name only when open. Each fixture query reads the pairing
and result first, asks the selected court only for unfinished games, then
reads the kickoff only if the booking is open. A court switch can change
dependencies even when both venues are pending.

Every refresh still compares fields and requests the whole board. Matching
blocks, joining tuples and tracking reads can outweigh a simple row split.
Rolling the window also changes many query inputs at once.
