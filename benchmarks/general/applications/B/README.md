# Support queue totals and first escalation

A support dashboard receives a complete tab-separated export on each poll.
It shows the number of cases in each workflow state and lets an agent jump
to the first escalated case. The export lists cases in opening order.

`cases(seed)` starts with an empty dashboard, loads 1,200 synthetic cases and
supplies 23 further snapshots. Each refresh has zero to four actions. A case
can change state or move to another team, or a new case can arrive. Team
names vary in length, so even one transfer can shift many later rows. The
client receives the bytes alone.

## Reply

A state field is exactly a line feed, a single recognized letter and a tab.
The header supplies the line feed before the first case. Each matching triple
counts even if the rest of its row is incomplete. Tags cannot overlap since
neither the letter nor the tab can start a tag. Unknown letters and an
unmarked first line contribute nothing. These rules also define the answer
for arbitrary binary fragments.

`scan(data)` returns the byte length, first two bytes, last two bytes, a
tuple of counts and the byte offset of the first escalated letter. The
offset starts at zero and is -1 when absent. Counts follow this order.

| Letter | State |
| --- | --- |
| N | New |
| A | Assigned |
| W | Waiting for a reply |
| P | Paused for review |
| E | Escalated |
| C | Closed |

For example, `b"state\tcase\nN\t7\nE\t8\n"` gives
`(19, b"st", b"8\n", (1, 0, 0, 0, 1, 0), 15)`.

## Combining fragments

`merge(left, right)` adds the counts and checks the two bytes on either
side of the join. A tag that crosses the join must start with a line feed on
the left and end with a tab on the right. Neither two-byte edge can contain
a whole tag. Consequently the extra counts cover exactly the missing tags.
The first escalation comes from the left, the join or the right in that
order, with offsets adjusted for the left length. This reconstructs the
summary of concatenated bytes under any grouping.

## Updating a dashboard

Create a fresh `special()` and call `apply(data)` for each snapshot. The
instance divides possible tag starts into windows of 2,048 positions. It
keeps the two extra bytes needed to read each window's final candidate tags.
Thus each complete tag has exactly one owner, even on a window boundary.

An exact comparison at the same offset lets unchanged windows keep their
counts. The dashboard subtracts removed counts, adds replacements and uses
a byte search for the first escalation when one exists. Replies contain
immutable values. Storage grows with the current export. Comparisons can
still read the whole snapshot, and an insertion near the start can force a
full recount. The format assumes fields contain no raw line breaks.

Run `python3 -B check.py` on Python 3.10 or later to compare both feeds with
a separate line parser and test arbitrary bytes, split fields, changing
lengths, independent instances and saved replies.
