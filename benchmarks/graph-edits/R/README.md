# Worker settings and an unsigned multiplier

`workload.cases(seed)` builds two synthetic, fixed computation graphs using only the Python standard library. Each stream starts with an empty edit. Every input and computation has a path to at least one target.

| Case | Inputs | Nodes | Targets | Frames | Full node calls |
|---|---:|---:|---:|---:|---:|
| `r-worker-profiles` | 290 | 568 | 32 | 80 | 45,440 |
| `r-gate-multiplier` | 32 | 1,408 | 32 | 64 | 90,112 |

## Sparse configuration edits

Eight media jobs run in four worker pools. Each job and pool combination needs a complete configuration line. Each setting takes the first value other than `None` in the following order.

1. The individual deployment
2. The job across pools
3. The pool across jobs
4. The global default

Zero retries and zero delay are explicit overrides. Pool limits cap workers and the timeout for each attempt. The number of slots is the worker count times the prefetch count. The retry budget includes a timeout per attempt and a fixed delay before each retry.

The graph shares 24 pool settings. Each of the 32 deployments has six job overrides, six local overrides, two limits, two derived quantities and one output line.

Each action changes or resubmits one setting, or saves workers and prefetch together. A shared edit can reach many profiles, while a more specific override or a cap can leave the final lines unchanged. Targets are ASCII bytes with one trailing line feed, ordered by job and then by pool. The budget excludes scheduling delays. Resource limits apply per deployment.

## Broad circuit edits

Two unsigned 16-bit buses drive a combinational multiplier. Inputs 0–15 carry the first operand and 16–31 the second. Each bus and the 32-bit product are least significant bit first. Every wire carries an integer zero or one.

The circuit forms 256 partial product bits with AND gates. It adds the shifted rows using 16 half adders and 224 full adders. Each addition preserves the bits below the shift and passes its final carry into the next accumulated word. After processing j rows, the accumulator equals the first operand times the low j bits of the second operand. The next row contributes the first operand shifted left by j if bit j is set, or zero otherwise. Keeping the high carry preserves the exact sum.

Seven directed input pairs cover zero, large products, carries and swapped operands. Swapping the alternating bit patterns changes every input bit while preserving the product. Another 57 pairs are pseudorandom. Each edit replaces only changed wires.

This models functional gate simulation. It omits physical timing and hazards. For ordinary multiplication, Python's integer product is the simpler computation.

## Reproduction

Run `python3 -B -bb check.py` in this directory. The checks use seeds 1 and 2, validate graph structure and exact value types, and replay all callbacks in forward and reverse frame order. Independent references resolve settings directly and multiply the two decoded integers. Extra checks cover override precedence, caps and all 256 pairs in which each operand has exactly one set bit. No benchmark timing is performed.
