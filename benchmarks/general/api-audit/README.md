# Adversarial checks for TopK and SnapshotReducer

Run `python3 -I -B -S -bb audit.py` from this directory with regular GIL CPython. An optional `--root PATH` points to a trusted checkout containing `speedups/ranking.py` and `speedups/revisions.py`. The script runs those two sources directly and prints JSON coverage counts and SHA-256 source identities. It uses no application fixtures or clocks.

These are independent answer calculations plus implementation-specific invariant checks. A changed layout can require audit changes even if the public result is correct. Run in a clean process. The release tests use CPython reference counts and weak references. A short search-window check temporarily observes C calls on the current thread and restores the previous profile hook.

## Ranking

The oracle groups ascending IDs into score buckets, then visits buckets in decreasing score order. It checks 16,000 histories covering every five-position binary initial table, every k and every ordered pair of one-position binary writes. Five is the smallest table that can take the sparse path for one write. The audit also checks 462 mixed batches, ties, no-ops, duplicate and invalid requests, large signed scores, sampling thresholds, growth, trimming, depletion, independent instances and saved results. It injects three failures just after writing the new answer and checks complete rollback.

A fixed cutoff is the pair `(floor, -edge)`. For each distinct changed ID, subtract one if its old pair qualified and add one if its replacement qualifies. This counts the new qualifying set exactly, even if the owner of the cutoff moved. Unchanged qualified IDs were already retained. Every qualifying newcomer was touched. Sorting the union puts the qualifiers first. The audit checks membership as well as the visible prefix, the reserve size and key order after updates.

Three details matter when interpreting costs and retention.

* With 128 scores, k = 32 and 32 low-only edits, a fresh selection still occurs. Cheap below-boundary handling applies to sparse batches after initialization. A changed batch naming at least a quarter of the IDs can trigger sorting even when no winner changes.
* Starting with scores 33 down to 1 and k = 16, raising ID 32 to 3 fills the reserve while the original finite cutoff remains. An all-ID reserve reached by growth can still lose an ID below that cutoff.
* A large former score can remain as the live boundary. A reference-count check observed exactly one such reference in a sole-winner case. The original batch was released, and the former score was released after refill.

## Snapshots

An opaque summary holds separate even and odd byte lanes and two counts of unequal adjacent pairs. Concatenating after an odd-length left operand exchanges the right lanes. The only new pair crosses the join. Unequal two-byte patterns cannot overlap themselves, so removing all copies and measuring the length change independently verifies each count. The audit interleaves the lanes to reconstruct the exact bytes for every stored subtree. Access, equality, hashing, printing and truth tests on a summary raise errors outside the callback helpers.

One test covers all 256 ordered transitions between four-block binary layouts after activating the tree. Other checks include shifts, unequal replacements, cutoffs around 4 KiB and changing block widths, 19 individual callback interruptions in one update, retry behavior and saved replies after clearing the reducer.

The 255-summary limit is reachable. Begin with four 1,024-byte leaves, append 120 separate 512-byte fragments, remove the first 4,096 bytes and append eight more 512-byte fragments. The current length is 65,536. Every surviving leaf has the minimum length, producing 128 leaves and 127 internal nodes. In general each leaf has at least half the chosen width and the document stays within 64 widths. A full binary tree has one fewer internal node than leaves. The audit checks all live summary identities against this tree and explicitly saved replies. The recursive inspection helper breaks its own closure cycle before checking lifetimes.

The interior search passes the remaining credit from the left recursion to the right and charges the full search width before each find. Six 32,768-byte challenges produced 33 observed calls. The maximum total on any one was 130,048 against its 131,072-byte limit. Equality and edge comparisons are separate work.

## Scope

Regular CPython 3.10.22, 3.13.18 and 3.15.0 agreed. The snapshot checker handled 1,543 successful calls, including 872 indexed states, and retained 57 replies across later changes. These finite tests found no answer or rollback discrepancy. They do not establish a speedup or bound memory owned by callbacks, callers or arbitrary summary payloads.
