# How far does a first-match certificate transfer?

**Verdict — a useful niche optimization.** It can eliminate most predicate evaluations when matches are stable or briefly preempted. An explicit index is a stronger choice for frequent nested changes. These tests compare work, with no elapsed-time claim.

## New application and challengers

A factory revises one day's planned output at a time. Return the earliest three-day window whose combined load exceeds 14 units, or −1. Return the initial index and every subsequent index, including duplicates, in order. Each of the two seeded plans has 2050 days and 2048 candidate starts. The algorithms generalize to pure, fixed-width local predicates and in-place point writes.

* **Search** scans from the beginning each time.
* **Single** implements the original certificate for widths of at least two. Its first hit proves the preceding starts failed. Repair is limited to the changed starts unless the edit can destroy that hit. In that case it scans from the first changed start to the next hit.
* **Pair** adds a second certified hit when it can be learned locally. It never searches a distant suffix solely to fill the backup.
* **Index** materializes one bit per candidate and one bit per nonempty 64-bit word. It reevaluates only affected starts, updates changed words, and extracts the least set bit twice for a nonempty lookup. It skips reselection if no truth value changed. The two-level implementation supports up to 4096 starts with all masks bounded to 64 bits.

Both certificate methods keep the original initial decision. They stay on full scans when the initial match is among the first 32 starts or the candidate count minus the width is at most 32. No method sees later requests.

The design draws on familiar techniques from incremental view maintenance, cached supports in constraint solvers and hierarchical priority bitmaps. I make no novelty claim.

## Why the second hit works

For width w, N candidates and edited cell i, the affected starts are exactly the possible windows in [max(0, i − w + 1), min(N, i + 1)). Internally N denotes exhaustion. The backup is unknown (−1), the exact next hit, or N if there is no further hit.

When an edit is before the winner, the old winner is the first surviving hit beyond the affected interval. When an edit covers the winner but ends before a known backup, that backup serves the same purpose. In either case, concatenate the first two local hits with this surviving tail and retain up to two known answers. The local scans are disjoint and include overlapping windows. If the local search fails before the winner, retain both certificates. If it fails while covering the winner, promote the backup. Without a proven tail, scan from the first affected start and forget the backup.

An edit to the right of the winner cannot change the answer. If it lies in the gap before a certified backup, inspect the changed starts for a new second hit. If it covers the backup, forget it. This last policy trades extra gap checks for resilience to unrelated edits. At most two indices carry over between writes. A lost certificate still permits a full linear search.

## Measured work

Run `python3 -B independent.py`. The table sums both fresh seeds (23 and 71). Each method column includes setup and all subsequent predicate calls. The initial column shows the discovery work already included in each scanning method. Index setup always uses 4096 calls across the two plans.

| Plan | Writes | Initial | Search | Single | Pair | Index |
|---|---:|---:|---:|---:|---:|---:|
| Brief overloads | 256 | 3855 | 282793 | 218869 | 4623 | 4864 |
| Nested overloads | 512 | 3855 | 491875 | 219381 | 147442 | 5632 |
| Harmless edits in the gap | 512 | 3855 | 561731 | 219253 | 5391 | 5632 |
| Persistent early overload | 258 | 3855 | 24495 | 3859 | 4629 | 4870 |
| Unstructured edits | 512 | 322 | 45089 | 364 | 393 | 5632 |
| Initial gate failure | 258 | 2 | 282795 | 282795 | 282795 | 4868 |

Every predicate evaluation reads three cells, adds twice and compares once. All engines copy the initial plan once, apply the same assignments and record one integer per reply. The script also prints scan calls including setup, dirty-bound calculations, backup writes, invalidations and promotions, word and summary writes split by phase, and selection calls. Counters are for the demonstration. The methods also incur branch and dispatch costs.

On brief overloads a temporary earlier match repeatedly disappears. Pair and Index both spend 768 edit predicates. Pair makes 386 scans including setup, computes 256 bounds and saves, promotes and clears a backup 128 times each. Index allocates 32 zero words per plan, inspects each word once at setup and retains a summary. Across plans it sets two words and two summary bits initially. It computes 256 bounds, does 768 bit tests and updates, writes 256 changed words and 256 summaries, and selects 258 times. Pair's advantage over Index here is only 241 setup predicates and smaller retained state. Relative costs of scan calls, branching and bit operations matter.

## Attempts to break the shortcut

Nested overloads insert two successively earlier winners and remove them in reverse order. Promoting the second forgets the original far winner. Every fourth write then rediscovers it. Index has a bounded update cost even under deeper nesting. The gap checks help when the early winner disappears soon, but on the persistent case they increase edit tests from 4 to 774. A lone initial overload at zero that immediately disappears defeats both fixed gates.

Pair pays for its maintenance when avoided suffix evaluations cover the extra local work and control flow. A promotion that skips d failed starts saves at least d predicate calls. Checking k intervening gap edits can cost up to k times w calls, plus up to w − 1 to discover a backup on insertion. An application with long-lived early winners can simply retain Single. If repeated suffix recovery dominates and storage permits, the index trades a full initial pass and linear bits for at most w predicate calls per edit.

The independent oracle recomputes sums using slices. Checks compare all ordered answers, final plans and retained replies after the engines go out of scope. Another 12288 transitions cover all four-cell binary inputs, all binary patterns of widths two and three, and every ordered pair of bit flips followed by reversal, checking the backup whenever known. The experiment does not cover shifting positions, changing predicates or nonlocal state.
