# Revisit reuse after a run of distinct values

A print room receives jobs such as `A 7` and `C 7`. Preparation extracts the card count. Finishing converts that count to trays of six cards. Both jobs need two trays. Sharing the second calculation works even though the job identifiers differ.

## How it works

Short requests use two nested maps. For larger jobs the mapper visits blocks of up to 256 items. A sample of raw inputs can trigger an exact check of the block. If all keys have the same eligible type and grouping saves at least a quarter of the preparation calls, an ordered dictionary gives the first occurrences. Expansion restores every position. A later grouped block covered by the previous raw table can use its final answers directly.

The intermediate table starts empty. After 16 positions without a hit, nested maps process up to 80 more positions without lookups. Sharing then resumes on the same iterator. A hit enables lookups through the rest of that block. Each new block starts with lookups enabled. A long unique prefix therefore cannot disable sharing for the rest of the job.

Only exact integers, strings and bytes enter the tables. Separate intermediate dictionaries prevent even colliding text and byte strings from being compared. They index one list of answers, so an answer of False or None is unambiguous. The tables and list clear together before a new admission would exceed 4096 keys.

## Order and limits

Each required preparation feeds its own finish or lookup before the next preparation. Sampling makes no extra callback calls. A map can consume StopIteration as early exhaustion, so the code checks the expected length before continuing. Both early exhaustion and directly raised StopIteration become RuntimeError. Other callback errors propagate.

The output list and final tuple take linear space. Other storage is bounded by the tables and block size. Cheap callbacks can cost less than sampling, hashing and collecting block results. Direct stretches can miss a short cluster of repeats, and one early hit can keep lookups active while later values are distinct.
