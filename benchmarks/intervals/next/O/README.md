# Certifying short interval answers from ordered joins

`candidate.make` accepts the reference interval class, items and the original scan, join and identity arguments. It uses the same width and state count. The evaluator assumes valid requests, immutable values, pure callbacks and the ordered split law. It uses object identity to recognize a returned operand. No value comparison or hashing is needed.

## A table of suffixes

Consider a scan with one state. For each right endpoint, group consecutive starting positions that share a suffix result. Mark the last position of each group with a bit. Its stored atom supplies the result for every start in that group. An atom can be one item or a complete block.

Append a new atom and examine the groups from right to left. Join each group's old result with the new contribution.

* If it returns the old operand itself, keep that group and stop. Every earlier suffix is an earlier prefix followed by this group's suffix. Associativity therefore preserves all those answers too.
* Otherwise, if the join returns the new operand itself, absorb that group into the new group and continue.
* If neither identity holds, abandon this table. Ordinary evaluation remains valid.

These checks prove the grouping inductively for the actual input. They require neither commutativity nor a promise that future joins will select an operand. To answer a query, take the row for its right endpoint and find the first set bit at or beyond its start. This retrieves a complete result without another scan or join.

For m atoms there are at most m insertions, m removals and m stopping comparisons. The masks can occupy O(m²) bits, so each short table covers at most 512 items and a complete-block table at most 2,048 blocks. Integer bit operations have a cost that depends on mask width.

## When work is shared

Short windows overlap by half. Their stride is the requested width clipped to 16 through 256. Each holds up to 64 exact replies. Once cache misses request 16 times the window's length in total, the evaluator tries to certify its singleton scans once. Edits discard only the windows covering a changed position. A failed attempt leaves local exact reuse available.

Long one-state requests start with direct scans. Two array lengths of missed demand or a whole-array request after edits admit a block index. Static blocks can use the same suffix proof. Otherwise a tree preserves left-to-right order. On edits it rescans dirty leaves and stops propagating a change when a parent returns its old contribution by identity. Unaligned edges still require scans. Long multistate ranges use the supplied reference class.

Repetitions cache powers separately for each position and reached input state. If doubling a power preserves both its outgoing state and its contribution object, further doublings have the same result. For a single step this proves the answer for every positive count. Ordinary doubling takes O(S log(count + 1)) work for S states, excluding callback costs. All tables belong to one engine. The larger exact cache holds 2,048 replies and at most 64 positions keep repetition tables. Contributions themselves can be large.

## Checks and limits

Run `python3 -B check.py path/to/interval.py` with a trusted reference file. The checks compare 4,364 replies per evaluator against independent calculations, including saved answers, duplicate edits, offsets and changing states. They also check 26,745 certified subranges across all 11 associative tables on three labels with zero as identity.

Each triple below counts scan calls, positions passed to scans and join calls, including setup. The first two rows use the same 1,024 distinct short intervals. Selection keeps the earliest highest-priority item. The affine calculation always returns fresh objects.

| Synthetic requests | Reference | Candidate |
| --- | --- | --- |
| Ordered selection | 1,024 / 16,896 / 0 | 126 / 1,057 / 113 |
| Ordered affine products | 1,024 / 16,896 / 0 | 1,026 / 16,898 / 1 |
| 33 whole-array selections after sparse edits | 64 / 1,520 / 186 | 64 / 1,024 / 63 |
| 33 short affine queries with distant edits | 33 / 462 / 0 | 1 / 14 / 0 |
| One stable repetition of length 2⁶³ − 1 | 1 / 1 / 124 | 1 / 1 / 1 |

These counts omit Python dispatch, slicing, dictionaries, allocation and bit operations. Cheap scans with little reuse may lose to direct calls. Fresh results can defeat certification, and frequent local changes can discard useful work before it pays back.
