# Storage for a growing event log

The total measures byte-days by adding end-of-day snapshots of a log and its index. Each daily batch contains a fixed number of events more than the previous one. The seed sets the first batch size, the growth rate and the exact mean bytes per event. Entries may vary in length.

The index records every event’s exclusive end offset. All entries use the smallest of four, eight or sixteen bytes that fits the final offset. Payload grows quadratically, so passing either capacity changes the footprint of the entire index. Even at the largest supported horizon the payload stays below 10³⁵ bytes and fits a 128-bit offset.

A migration keeps both stores active from day n divided by three through twice n divided by three, rounding both endpoints down. Other days need one copy. This forecast excludes compression, deletion, filesystem allocation overhead and temporary rebuilding space.
