# Archive digitization queue audit

An archive sends document packets to a scanner in queue order. A packet can be marked express before staff move it. The audit counts routine packets, express packets and priority inversions. Each inversion is a routine packet ahead of an express packet. The count is also the minimum number of adjacent exchanges needed to put express packets first while preserving the order within each class.

## Snapshot format

Each snapshot is a complete byte string. A record starts with the ASCII record separator (byte 30) followed by R for routine or E for express. The synthetic body contains a packet number, document series, storage box and page count, separated by tabs and ending in a newline. The body contains no record separators.

The audit recognizes every occurrence of either two-byte header, even in arbitrary binary input. Other bytes have no effect on the counts. A trailing separator can become a header when joined to another chunk.

For example, routine, express, routine, express gives three inversions. The first express packet has one routine packet ahead of it and the second has two.

## Reassembly and control

The reply is a tuple of the three counts in the order above, followed by the raw first and last bytes as one-byte strings. Both boundary strings are empty for empty input.

* `scan(data)` finds express headers in order. It counts routine headers since the last express header and adds the running routine count to the inversion count at each express header.
* `merge(a, b)` inserts any header completed at the join between the two header sequences. It adds both internal counts, pairs every left routine packet with every right express packet, and counts any new pairs involving the inserted header. The two header patterns cannot overlap. This accounts for every pair exactly once, so any grouping of adjacent chunks gives the same summary.
* `special().apply(data)` independently splits the current snapshot on express headers and counts routine headers in each gap. It uses linear temporary space for the split and retains no previous snapshot. Both full scans take linear work. Merging two summaries takes constant work for these bounded inputs.

Each seed starts with 640 to 800 packets. Across 28 to 36 snapshots the desk finishes a few packets, adds arrivals, changes priorities and sometimes moves newly expedited packets near the front. Even a small change can shift many byte positions. The audit measures ordering only. It does not validate packet contents or predict the time needed to scan them.

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare both seeds against a reverse scan and test binary data, split headers, empty chunks, different merge groupings and retained replies.
