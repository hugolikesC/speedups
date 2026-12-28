# Active reservations at an equipment rental desk

The desk tracks one current hold per rental kit, identified by a letter
from A to Z. A complete export lists changes in chronological order.
Each line contains a day, a time and a command. For example, these
entries leave B on hold and A available.

```text
01 0820 +A
01 0915 +B
01 0940 -A
```

Each seed produces 24 daily exports starting on day 15 of a 38-day log.
There are 14 to 23 changes a day. Each change selects one of three popular
kits with probability 0.4 and one of the other 23 otherwise. Holds and
releases alternate for each kit in the complete log. On some days one
transaction arrives late and enters the next export at its original
position. Every input is a complete byte string.

## Exact byte rule

A plus sign immediately followed by an uppercase ASCII letter places a
hold. A minus sign followed by such a letter releases it. The last command
for a kit wins. No other bytes affect status, including a trailing sign
without its letter. Order in the export is authoritative. The format
reserves these byte pairs for commands even inside malformed records.
The scanner does not parse timestamps or check line structure.

The result contains the held mask, the mask of kits mentioned by any
command, and the first and last bytes as one-byte strings. Both boundary
strings are empty for empty input. Bit zero denotes A, bit one denotes B
and so on. The example gives masks 2 and 3. The second mask distinguishes
an explicit release from a kit with no entry.

## Processing

The scanner searches backward for each kit's last letter with a valid
preceding sign. To merge adjacent pieces, start with the left result,
apply the possible command crossing the join, then replace the status of
every kit mentioned on the right. Keep the outer bytes. This accounts for
each command exactly once since its two bytes are adjacent. Concatenation
therefore gives the same result under either grouping, with the empty
summary as identity.

The online implementation retains one snapshot and its reply. When the
old bytes are an exact prefix, only letters in the added bytes need a
search. The preceding sign may be the old final byte. Any other change
triggers a full scan. Checking a prefix can read the entire old export.
Backward searches can examine the whole search region for each of the
26 kits. The result size is fixed. This model cannot represent multiple
concurrent holds on the same kit.

Run `python3 -B check.py` using Python 3.10 or later. The checks compare
with a forward scan, cover all byte pairs at a join, test different split
positions and groupings, and revisit earlier replies.
