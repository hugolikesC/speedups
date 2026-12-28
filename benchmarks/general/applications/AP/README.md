# Building maintenance activity log

A maintenance dashboard polls a complete activity export. It displays the
number of new requests, starts or resumptions of work, holds for parts and
completed repairs in the current file. These are event counts. One ticket
can contribute several starts and holds.

A record ends at a line feed. Its first four bytes must be one of
`NEW\t`, `WRK\t`, `HLD\t` or `FIX\t`, where `\t` denotes a tab.
Everything after that tab is opaque. Unknown and empty lines contribute
nothing. An unfinished final line counts only when its line feed arrives.
The rules apply to arbitrary bytes without decoding.

## Snapshots and answers

Each seed generates 48 full polls of a synthetic log. Entries include a
minute number, ticket number, room and task. A ticket can move from new
to working, alternate between working and on hold, then close. Polls are
more frequent than uploads. A write can span two polls, and a reporting
period change clears the file. Only the complete bytes reach the reader.

`scan` returns a tuple of four counts in the order above, followed by two
pieces of boundary context, all grouped as `(counts, head, tail)`. The
head is up to four bytes from the beginning of the first line. The tail
is up to four bytes from the beginning of the unfinished line after the
last line feed. With no line feed the tail is `None`. A final line feed
gives an empty byte string instead.

For example, joining `b"NEW\t42\nHL"` and `b"D\t42\n"` completes a hold.
The combined counts are `(1, 0, 1, 0)`.

## Joining fragments

The scan counts the first complete line separately and searches for
line-feed-prefixed tags up to the final line feed. When the right fragment
contains a line feed, only its first line can change classification.
`merge` removes that line's separate contribution and adds the one for the
joined line. Without a line feed on the right, only the unfinished prefix
can grow. Four bytes determine each classification, so the combined summary
equals scanning the concatenation for any split. This also gives associativity.

## Online control

Each `special()` instance retains the last immutable snapshot and answer.
It checks equality first. On an exact extension it verifies the entire old
prefix, scans the appended bytes and merges. A truncation, correction or
other replacement triggers a fresh scan. Equality and prefix checks can
read the whole old snapshot. Scanning is linear, merging uses constant
work and the appended slice can require space proportional to its length.

Run `python3 -B check.py` on Python 3.10 or newer. The checks use a separate
line-splitting reference and cover binary data, unaligned splits, both
merge groupings, interleaved instances and saved answers.
