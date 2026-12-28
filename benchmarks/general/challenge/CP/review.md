# Occurrence queries with direct value storage

The useful transfer is to repeated rank queries on immutable columns.
The submitted cursor index skips irrelevant values and can serve different
projections of the same positions. When a job has just one projection,
storing the values themselves can avoid repeated extraction.

The competitor handles requests in order without looking ahead. It splits
LF-aligned blocks of at least 1,024 bytes where available, stores actual
ticks in byte-addressed lists, and shares a single growing prefix of
records across queues. Each successful queue search groups through the
hit plus up to 127 further rows. A miss marks that label exhausted.
A third distinct miss or an open-ended page drains the remaining rows
once. Grouped records preserve duplicates and input order.

For the supplied logs, one 1,028-byte split yields 49 complete lines that
serve all 88 reads. This includes a block copy and materialization of
unrequested lines. For a full queue export the competitive baseline is
one pass grouping actual records. Both that baseline and the competitor
pay for the groups and every returned tuple. The submitted cursors can
spend their scan budget and still need a full index. An export requesting
each queue just once leaves no repeat hits to repay those initial scans.

**The competitor risks overreading large sources.** One rare queue
near the end makes the competitor retain almost every preceding record,
where a single native search could store one position. A long line can
likewise extend a block far beyond its target. The benefit depends on
rank locality, projected value size and reuse. No runtime claim is made.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
The checks compare ordered values and exact recursive types, including
saved replies, empty lines, block boundaries, misses and large ranks.
