# Skipping scans of active keys with two progress thresholds

An archive reader has consumed 1,000 bytes. Two pending range requests finish at offsets 1,200 and 1,500. A block of 100 bytes advances both requests without completing either. Reading another 150 bytes completes only the first. A single counter can track both requests through these blocks. The second request stays pending until the counter reaches 1,500 bytes.

## Representing progress

In `experiment.py`, each input row advances every active key by the same nonnegative integer amount. An ordered map stores each key's rule, starting counter, reported count and next threshold. Subtracting the starting counter from the current counter recovers local progress, even after many rows with no visits to that key. Working storage follows the peak number of active keys. Reading an unknown key creates no entry.

Each rule is fixed and depends only on local progress. Rank gives the cumulative event count. It starts at zero and never decreases. Select gives the earliest local progress that reaches a requested event number, or infinity if unreachable. The next global threshold is the starting counter plus the result of select for the next event. A single rank call finds the last event reached by a large batch. The program emits every intervening event in order.

A row is atomic. Events follow key insertion order, then increasing event number within each key. Only then does the program read, create, replace, remove or move a binding. Replacement resets progress in place. A move preserves progress and puts the new key last. This order would be wrong for consumers that need events interleaved by crossing time within a batch.

## Choosing which keys to visit

Keep one key with the earliest exact threshold and a lower bound on the thresholds of all other keys. If the counter stays below the bound, only the named key can be due. Check it and update its prediction if necessary. When the counter reaches the bound, scan all active keys in order and rebuild both thresholds. Equality matters because two keys can become due together.

If a new key is due first, the old minimum becomes the bound. Other insertions lower the bound as needed. Removing the named key leaves the bound in force for everyone. Removing another key can leave the bound too low. This can trigger an extra scan. Each key's own threshold prevents a false event. Two consecutive requests for full scans trigger 32 rows of direct evaluation starting on the second request. The final pass rebuilds predictions.

## Observed costs

In a periodic workload with 12,300 rows, 12,043 distinct keys and at most 12 active keys, direct evaluation visited 147,522 entries. Checking each key's threshold every row took the same number of visits. The two thresholds led to 50 scans of 12 entries and 51 individual visits, or 651 visits in total. Both predictive methods called rank 101 times. All three agreed on the order and contents of 101 events and 257 successful reads, and on the final state.

The 651 visits exclude 24,550 global threshold tests, 663 checks for a new minimum, 243 edit checks and 51 extra map lookups. Both predictive methods computed 12 initial thresholds and made 101 updates. These counts depend on the workload. Replacing two keys repeatedly in a 520-row case caused 255 unnecessary scans with no events. Frequent ties, short bursts and expensive output can also erase the benefit of skipping visits.

## Sharing work across applications

The programs in `trial.py` report visible frame changes on a display wall, award every level earned in a cooperative game and order whole packs of components for production batches. Channels with identical rules and starting progress share a state calculation. Each recipient still gets its own notice in slot order. The adverse case replaces a player after every encounter, separating starting points. When the group count exceeds half the slot count, the program switches to individual thresholds.
