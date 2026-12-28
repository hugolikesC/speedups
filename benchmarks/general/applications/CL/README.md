# Customer support response turns

A review panel receives the full transcript view on every refresh. Sessions
appear together in display order, with at most one open conversation at
the end. The panel measures how many times customers got a human reply
and the largest number of consecutive customer messages before a reply
or a session boundary.

## Wire format and answer

Each record starts with a byte identifying its role. Byte 1 marks a
customer message, 2 marks a human reply, 0 closes a session and 3 starts
an internal note. Bodies in the generated data are printable ASCII.
The counter treats every byte above 2 as inert, including note markers.
The three reserved bytes always count, wherever they occur. This defines
the operation on arbitrary binary fragments, even inside a record.

A turn is a maximal run of customer markers after ignoring inert bytes.
A human reply answers one preceding turn. A close immediately after a
turn leaves it unanswered. A trailing turn is still pending. No judgment
about the content or quality of replies is implied.

The result is a tuple in the following order.

1. Customer messages
2. Human replies
3. Session closes
4. Turns followed by a human reply
5. Turns followed by a close
6. Longest customer run, including a pending run
7. Leading customer run length
8. Trailing customer run length
9. First significant marker, or None if absent

For example, the markers 1, 3, 1, 2, 1, 0, 1 yield
`(4, 1, 1, 1, 1, 2, 2, 1, 1)`. An empty snapshot has eight zero counts
and a final None.

## Composition and manual processing

Filtering the two halves separately preserves the same marker sequence
as filtering their concatenation. Only one adjacency crosses the join.
The left trailing run and right leading run give the only new candidate
for the longest run. The leading run extends through the left half only
if that half has no replies or closes. The trailing rule is symmetric.
A fragment without significant markers is an identity. These rules make
both orders of grouping three fragments describe the same stream.

The manual implementation keeps the previous bytes, significant markers
and immutable answer in one panel. It checks for an unchanged prefix and
summarizes only appended data when possible. On other edits it filters
the complete snapshot. Body changes can preserve all markers, in which
case it retains the answer. A changed marker sequence requires a fresh
summary on this path. No edit positions are supplied.

Scanning is linear in bytes and uses temporary space proportional to
the number of markers. Merging uses a fixed number of integer operations.
Even an append requires validating the old prefix. Replacements can
require a full rescan. The panel retains at most one snapshot and its
marker sequence between calls, plus the answer.

## Inputs and checks

Each seed produces 48 views. Routine live conversations give way to
batches of closures during a rush. The archive then holds the latest
64 sessions. A review pass adds notes, corrects message roles and
restores missing replies. Switching to a quieter desk replaces the view
and introduces repeated snapshots.

Run `python3 -B check.py` on Python 3.10 or later. It uses a separate
byte-by-byte reference and checks both seeds, unaligned splits, binary
fragments, empty and maximum-size inputs, independent panels and saved
answers.
