# Three changing slots can force a complete rebuild

A publisher generates localized page paths from seven locales, seven sections and fifteen topics. Their Cartesian product gives 735 permanent paths. Three rotating notices each supply a section slug for one additional path. Every revision changes those three slugs. A second variant keeps the notices in the input but omits them from the published rows.

There are 32 input slots. Place the rotating slugs at zero-based slots 8, 16 and 31. Then rotate the slots by one position in every frame and adjust every row index by the same rotation. Every row still reads the same three values in the same order. This gives a check on the entire output and isolates the cost of the layout.

## Why placement matters

The candidate's path replay checks a quarter position, the middle and the final slot. If all three differ from the previous frame it immediately recomputes every row. In this example the third operand of every row is stable, so the separate fixed-prefix plan never starts. The first two frames differ, so replay has already built the reverse lists of readers. The three probes bypass those lists.

After rotation the changing positions are 9, 17 and 0. The probes miss them. A scan finds three changes, below the fallback threshold of one third of the inputs, and the reverse lists identify exactly three rows or none.

| Notices | Slot rotation | Row evaluations over 33 frames | Result tuples observed | Evaluations with reader counts |
| --- | ---: | ---: | ---: | ---: |
| Published | 0 | 24,354 | 33 | 834 |
| Published | 1 | 834 | 33 | 834 |
| Omitted | 0 | 24,255 | 33 | 735 |
| Omitted | 1 | 735 | 1 | 735 |

The counts include initial evaluation. With the notices published, full replay formats 738 paths in every frame. Selective replay formats 738 initially and three in each of 32 later frames. The check also counts initial strings and tuples plus positions whose objects differ by identity from the preceding frame. Those string counts agreed with the evaluation counts here. Object identity is diagnostic only. Correctness depends on values, types and order.

The gap can grow. For q at least four, use 4q slots, reserve the same three probe positions and assign the rest to q − 1 locales, q − 1 sections and 2q − 1 topics. Increasing q increases the number of stable paths while only three notices change. With R rows and F frames, the aligned case evaluates FR paths. Selective replay evaluates R + 3(F − 1) with notices published. It still copies R output references per changed result tuple. With the notices omitted all frames can share the initial tuple.

The positions are deliberately adverse. Among all sixteen cyclic rotations of a smaller instance, one forced full replay. That observation says little about the frequency of this layout in production.

## A guard based on reader counts

The audit includes a separate path evaluator that scans slots and accumulates the row references of changed inputs. Once the number of references reaches R it can stop scanning and evaluate all rows from the complete new frame. Otherwise it updates those listed positions, possibly more than once. Every write reads the same current inputs. An empty list permits reuse of the exact preceding result tuple.

Let A count rows with at least one changed operand and D count changed operand occurrences, including repeats within a row. Then A ≤ D ≤ 3A. The guard performs min(D, R) row evaluations, at most three per affected row in aggregate. It also pays for three reader references per row, slot comparisons, temporary lists and output construction. Both large examples needed 1,024 slot comparisons after setup. Three probes alone can be cheaper on genuinely dense changes. The bound covers row counts, so a few very long strings can still dominate costs.

The same guard could help a report renderer where three changing captions share an input array with thousands of stable table cells. Any implementation that caches intermediate values must also refresh them on a full rebuild before the next incremental update.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the two trusted modules. A separate reference tests each possible hour start, rounds prices by quotient and remainder at each stage, and joins path components. The checks include all 27 triples over three slots and all 729 ordered pairs of three-slot states over three values for each operation. They also exercise repeated indices, duplicate rows, overlapping price roles, a late discount conflict, a late prefix change, large prices, empty inputs and a single reader in wide frames.

All 67 jobs matched the reference for both direct and improved evaluation across 268,148 row positions per method. The separate guard matched on 43 nonempty path jobs. All 177 retained replies passed a second check. These bounded examples establish a cost hazard and provide no elapsed-time comparison.
