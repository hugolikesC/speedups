# Customer support queue counts from full exports

A support dashboard receives a complete byte string at each poll. Each
synthetic line contains a ticket code, a status marker, a channel and a
topic, separated by spaces. The dashboard counts new, active, on-hold
and escalated tickets, in that order. Completed tickets remain in the
export until archived and do not contribute to those four counts.

The six fields of a reply are the counts of `[NEW]`, `[ACT]`, `[HLD]`
and `[ESC]`, followed by the first and last four bytes of the input.
Short inputs contribute all their bytes to each edge. The counts describe
literal markers anywhere in the bytes. A partial line can contain a
complete marker. A truncated marker contributes nothing. Each generated
line has one status and the other fields cannot contain these markers.
For arbitrary binary input the same byte rule applies, without decoding,
line validation or deduplication by ticket code.

## Workload

The first export contains 820 tickets. Over 30 more polls the queue
usually receives one to three status updates and occasionally a new
ticket. New work can be assigned or escalated, active work can enter
a hold, and completed work can reopen. Every twelfth poll archives
completed tickets, imports 100 to 139 more and regroups the export
by status and ticket code. Each poll supplies only the full bytes.

## Combining scans

Every marker has five bytes and begins with an opening bracket that
occurs nowhere else in the marker. Occurrences cannot overlap. Any
marker crossing a cut lies within the last four bytes on the left and
the first four on the right. Neither edge alone holds a complete marker,
so every match in their concatenation crosses the cut. For example,
joining `[E` to `SC]` adds one escalation. Adding the two counts and
these crossing matches counts each occurrence once. Truncating the
combined prefixes and suffixes reconstructs the outer edges. This gives
the same reply for any grouping of consecutive fragments.

## Manual implementation

The online counter partitions possible marker starts into pages of 2,048
positions. Each page includes up to four extra bytes from the next page
to complete its last possible marker. A whole-page count therefore
belongs to exactly those starts. On the next snapshot, the counter reuses
a page only if its length and every byte, including the extra bytes,
match at the same offset. Otherwise it counts that page again.

The first poll pays for slicing and scanning the pages. Later polls
still compare bytes and sum counts. The cache holds only the latest
pages and their counts, with old and new pages coexisting during an
update. Both work and storage are linear in snapshot length in the
worst case. Inserting a byte near the front or regrouping many tickets
can invalidate most pages. Short snapshots use a direct scan.

Run `python3 -B check.py` here. It checks complete replies against an
independent pattern matcher, both merge orders, arbitrary binary input,
page boundaries, separate instances and saved replies.
