# Sparse production counters

Two lines log four signed adjustments per interval. Most intervals have no activity, so compact rows consist almost entirely of single digits and separators.

`empty` covers an idle job. `limits` mixes escaped names, legal whitespace, signed zero and both inclusive value limits. `pulses` fills both tables to capacity with corrections at the end of red batches and counts at the start of blue batches. In `shift`, two changes follow 4,095 spaced rows.

`padding` adds an illegal zero after minus zero. `unfinished` omits the closing array bracket. The checker repairs each error and verifies the decoded counters. Standard JSON accepts `rollover` and `excess`. Truncating the last red value in `rollover`, −2¹⁰²⁴, to 64 bits would yield zero. The checker identifies that outlier exactly and flags the extra blue row separately.
