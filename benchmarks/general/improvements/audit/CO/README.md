# A short decisive suffix can still trigger a full history scan

In one stock example the last seven events determine the answer. The stock implementation can allocate three buffers of half the history length before it uses that information. Similar changes just outside the sensor and wrapping search limits send an arbitrarily long, irrelevant prefix to forward replay.

## Differential checks

Run `audit.py` with the original and improved Python source files as its two arguments. The audit uses synthetic histories and an independent forward replay. It compares complete ordered results from both implementations, requires plain tuples of plain integers, and checks saved replies again after later calls. All 19,632 histories agreed across 50 batches, including empty batches.

* Stock checks cover all 216 possible ordered triples of inverse pairs at lengths 64 and 65, every reset position in selected histories of lengths 63 through 65, and every initial level.
* Wrapping checks cover every initial column and all width triples whose widths plus three sum to 24, 25 or 26. These straddle the first line's capacity after accounting for spaces.
* Sensor checks cover every start and constant sample code just below, at and above lengths 16, 32 and 64.
* Across all three applications, the audit introduces resets or changes near block boundaries. Replacing the prefix through the change with its exact resulting state must preserve the answer. Each transformed pair appears in the same batch.

## When the answer is already fixed

Append each tail below to 64 copies of a 65-event block. The block consists of 64 copies of code 2 followed by 5 for stock, or 64 copies of code 7 followed by 9 otherwise. The audit also checks 16 copies. For each tail the final value is identical for every legal incoming state. Removing the tail's first event restores at least two possible answers.

| Tail in event codes | Total events | Final value | Work in the longer example |
| --- | --- | --- | --- |
| Stock reset, then three pairs of 1 and 4 | 4,167 | 0 | 6,249 bytes in three buffers |
| Stock four 3s, then three pairs of 1 and 4 | 4,170 | 11 | 6,255 bytes in three buffers |
| Sensor three 1s, then 64 copies of 8 | 4,227 | 6 | 4,227 prefix row reads |
| Wrapping two 12s, then 128 copies of 7 | 4,290 | 7 | 4,162 prefix row reads |

The last three inverse pairs trigger two strided slices and a translation. Each holds floor(n / 2) bytes. These are derived payload sizes, excluding object headers and any additional allocations. Even a reset immediately before the pairs is discovered only after these buffers are made.

For sensors the final 64 events preserve multiple states. The three preceding low samples bring every state down to at most six, and the remaining samples settle at six. For wrapping, two consecutive words of width 12 force column 12. The next 128 words retain an initial phase difference if considered alone. Both proofs extend only a few events beyond the respective cutoffs.

The prefix counts come from isolated calls to the unchanged prefix evaluator from state zero, using independent transition rows that count lookups. They exclude suffix tests, last-reset searches, anchor comparisons and table construction. The two units in the table describe different costs.

## Guard the expensive branch

Before starting a whole-history comparison or replay, try extending the current suffix proof. The audit's `guard` demonstrates the original finite-state composition rule over at most 256 trailing events. For suffix function F and prepended transition T, the new function is F applied to T of each legal input. A constant function proves every earlier history irrelevant. Otherwise the guard defers. Its first proofs in the table occur after 7, 10, 67 and 130 events respectively.

For S states the demonstration computes up to 256S map entries after building transition rows. In a production implementation the existing stock reverse sum can run briefly before the pair check. Sensor endpoints can be tried over one longer span, and the wrapping window can grow once before replay. Reusing these specialized checks avoids setting up a separate map. A longer guard adds work on persistent distinctions and merely moves the cutoff. The same tradeoff arises in replaying a drawing editor's opacity changes. A few consecutive reductions can force every possible starting opacity to zero even without an explicit reset.

## A separate limit when a prefix really matters

Two 4,160-event sensor streams repeat a block of 7s ending in a single 9. Both codes preserve states seven and eight. For period 64 the prefix evaluator reads 192 transition rows from start zero. For period 65 it reads 4,160. In the latter stream every 64-byte window identifies its phase by the position or absence of the marker. The next equal window lies just beyond the largest candidate shift.

The audit's `fixed_blocks` tries one candidate period up to 256 with at least four copies. It verifies the entire overlap before skipping anything. One whole block returning to its starting state justifies skipping all remaining whole copies, followed by exact replay of the partial block. For these two streams it uses 192 and 195 transitions respectively, plus discovery and a linear byte comparison. A changed final marker fails verification.

For order-preserving transitions, iterating one block from a known start is monotone after its first move and reaches a fixed point within S applications. Wrapping can have longer cycles. The demonstration defers on a width-seven cycle, where the existing general cycle detector remains useful. An accidental early match can also hide a longer period. These observations concern work counts and correctness only.
