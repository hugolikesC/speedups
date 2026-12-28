# Support desk outcomes during shift handovers

A support desk reconciles a daily contact log after closing. Staff want
updated counts of open contacts, completed contacts, callbacks and contacts
that left the queue. Every poll supplies a complete byte string. The client
receives no edit locations.

## Data and counting rule

`cases(seed)` produces three synthetic reporting days. Each begins with an
empty snapshot, followed by the first export and ten revisions. A ten-hour
shift has 720 to 1,080 contacts. Records contain a six-digit time of day,
channel, subject and outcome separated by tabs, ending in LF. Most changes
resolve open contacts or insert late records from the first and last hour.
One interior correction occurs each day. One poll per day cuts through
the final status field.

The summary contains four integer counts in the order OPEN, DONE, CALL,
LEFT, followed by the first and last five bytes. Each marker consists of
one tab, the four uppercase letters and one LF. A fragment shorter than
five bytes supplies all its bytes at both ends. An empty snapshot returns
four zeros and two empty byte strings.

The rule applies literally to arbitrary binary input. It counts a complete
marker even if preceding fields are malformed. A trailing status without
LF does not count. The report counts records and assumes each contact
appears once in a complete export. It performs no validation or deduplication.

## Joining summaries

`scan` uses four byte counts. A marker cannot overlap itself because the
only tab is its first byte. To combine two summaries, `merge` counts markers
in the left suffix followed by the right prefix. Each half holds at most
five bytes, so every six-byte match there crosses the join. Every crossing
match fits in those ten bytes. Adding these counts to the two interior
counts accounts for each marker once. Concatenating and trimming the
corresponding ends also gives the exact boundaries of the combined input.
This construction is associative and the empty summary is its identity.

## Online specialist

Each `special()` instance keeps one middle block and its counts. On a fresh
snapshot of at least 512 bytes, the initial block excludes one fifth of
the bytes at each end. On the next call, `apply` verifies the entire block
at the old offset. If it moved, a 32-byte prefix search nominates one new
offset for full verification. A miss rebuilds the block. Short inputs
clear it and use a full scan.

For a verified block occupying offsets L through R exclusive, count the
prefix ending just before L + 5 and the suffix starting at R − 5.
The prefix captures markers starting before L. The suffix captures
markers ending past R. These sets are disjoint because the block is
longer than five bytes. Adding the block counts gives the exact totals.

Verification, searching and rescanning can still take linear work.
Repeated prefixes can hide a usable match. Interior edits may incur a
new allocation and a full recount. The specialist retains at most one
snapshot's worth of block bytes, plus constant metadata.

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare
with a separate line-based count and cover arbitrary byte splits, both
merge groupings, moved blocks, partial markers, independent instances
and saved replies.
