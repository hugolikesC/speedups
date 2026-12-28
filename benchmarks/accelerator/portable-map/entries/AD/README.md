# Bounded reuse for a first batch

A long run of unique keys can exhaust a lookup table before repeated values arrive. This map considers reuse afresh in blocks of up to 2,048 positions. A block of mostly new values can go straight through the callback without filling the table.

Small inputs use direct mapping. Before comparing or hashing any input, the reuse path checks the exact type of every item. Only homogeneous plain integers, strings and bytes qualify. Other inputs receive one call per position in order, including equal values of different types.

## Deciding how to process a block

An exact repeat of the previous block reuses its whole reply. Otherwise the map tries the existing table when it recognizes the first key. A miss discards only lookup work. A constant block can use one callback and repeat its result.

For larger blocks, a sample combines 32 adjacent keys with every 32nd subsequent key. A stride alone can repeatedly land on one phase of a periodic sequence. The prefix gives it several phases to match. A sample of entirely distinct keys favors direct mapping. So does a concentration of many distinct integers into very few hash values. These tests only decide which work to attempt. Equality of hash values never licenses a hit.

The remaining blocks use an insertion-ordered dictionary of distinct keys. When more than three quarters of the positions are distinct, the map falls back to direct evaluation. Otherwise it fills missing entries in first-occurrence order and looks up every position. The table is cleared if admitting the entire key set could exceed its budget. Clearing can repeat work on later positions, but no position receives two calls. The callback must be pure. A shortened direct map signals that the callback raised StopIteration, which becomes RuntimeError.

## Limits

The reusable table holds at most 2,048 keys. The previous block adds at most 2,048 more. Output storage grows with the job and temporary grouping storage is bounded by one block. Large keys and results can still occupy substantial space.

Type checks and sampling can outweigh a cheap callback. A sample may miss a repeated suffix, and a block with one late lookup miss can require two passes. The conservative capacity check may discard useful entries when most keys already fit. Structured integers sharing low bits still use full dictionary equality. Collisions missed by the sample can make grouping costly.
