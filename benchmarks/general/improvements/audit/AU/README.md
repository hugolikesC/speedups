# Equivalent schedule positions can inflate a cycle index

The independent replay, direct loop and indexed implementation agreed on every complete reply in 1,804 jobs covering 30,121 requests. The main limit I found is the cost of discovering a cycle when many schedule positions have identical futures. A short request can pay for all those positions before returning a handful of bytes.

## A line wrapping example

Take a line width of 255 and repeat the pair of item widths 1 and 2 exactly 1,361 times. Start empty, run one round and start the score at zero. A line holds exactly 85 pairs. The reply contains 16 copies of byte 255, a score of zero and an open line of width 3.

The index handles the first line separately. It then follows the next unplaced item until it finds a visited position. Each step advances 85 pairs modulo 1,361. These numbers are coprime, so the trace visits all 1,361 pair positions. Each has the same alternating sequence of future items.

An equivalent job has just two items and 1,361 rounds. It traces one position. For any integer h at least two, using 85h + 1 pairs gives the same effect with h completed lines. The checker covers h equal to 2, 3, 5, 8 and 16.

| Work for 16 completed lines | Original schedule | Reduced schedule |
|---|---:|---:|
| Equality checks to detect repetition | 0 | 2,721 |
| Schedule prefix additions | 2,722 | 2 |
| Line transitions traced, each with a binary search | 1,361 | 1 |
| Output bytes | 16 | 16 |

The trace counts follow from the modular step and the stopping rule. The detector counts its own comparisons. Both versions also locate the first wrap, locate the requested endpoint, build reply bytes and release their local data. The reduction builds a 128-entry prefix table and rewrites the request. These counts do not establish a runtime ranking.

## Verify the shortest repeating block before indexing

The proposed prepass in `audit.py` uses the Knuth–Morris–Pratt prefix function on at most twice a chosen period limit, here 64 items per period. Subtracting the longest proper border length from the probe length gives the shortest period p of the probe. Require at least two copies, a period within the limit and a schedule length divisible by p. Check every remaining item against the item p positions earlier. If any check fails, retain the original schedule.

To see why the probe suffices, suppose a whole repeating block of length q within the limit exists. The probe contains at least two copies. Its shortest period p is at most q. Shifting each position of the first block by p stays in the probe, so the first block is invariant under rotation by p. Consequently the greatest common divisor of p and q is also a period. Minimality forces that divisor to equal p. The entire schedule therefore repeats at p.

For a schedule consisting of c copies of a block, use the block and multiply every round count by c. This preserves the entire sequence of inputs. State, score and bytes agree step by step because these applications have no operation at the round boundary. The same proof applies to repeating conveyor instructions with continuous machine state. A per-round reset, fee or output marker would invalidate it.

The dispatch test uses 31 workers, 32 identical unrestricted tickets and 31 rounds. A trace advances by one worker modulo 31. The original performs one initial choice and 31 × 32 further bit selections during discovery. A single-ticket schedule with 992 rounds needs one initial choice and 31 further selections, plus 31 detector comparisons. Both return all 992 assignment bytes.

## Where the prepass loses

Changing the final item in the long alternating schedule costs all 2,721 comparisons before rejection. Removing it instead costs 127 comparisons because the odd length rules out period two immediately after the probe. Schedules with longer primitive periods receive no reduction. Setup also includes rebuilding the request tuple, which can dominate a short schedule with many clients. A caller that already knows its repeating block can pass it directly. Dense output remains a separate cost.

## Reproducing the audit

Run `python3 -B audit.py trial.py improved.py` with the two inspected modules. The reference expands only bounded inputs and independently computes remaining space, quotient and residual, minimum cyclic distance or stock correction. The tests exhaust short schedules over small alphabets for all four jobs, including every legal initial state in those ranges. Further cases cover zero rounds, empty requests, byte 255, late dispatch synchronization, overlapping and wrapped pixel windows, stock reversals and wide integer totals.

Every comparison checks exact tuple, integer and byte types, values and order. Reversing request order tests whether earlier discoveries influence later replies. The checker revisited 133 saved batches and replayed 133 shortened jobs through both implementations. Separately, 8,184 comparisons checked the bounded period detector against explicit block repetition on binary words. The trials are finite and do not prove the indexed implementation correct on all schedules.
