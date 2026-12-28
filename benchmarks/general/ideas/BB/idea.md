# One certificate for many consumers of a branch decision

An ordered view often contains many items that choose their work using the same small input. A change to that input can take a different path to the same decision. Keep the decision as evidence for a whole run of items, even when a shorter request has overwritten just the front of the view.

## Contract

Fix N slots, each assigned to one of G groups in any order. A request `(x, n)` returns the immutable tuple of the first n results, with `0 <= n <= N`. For every slot i the result must factor exactly as

```python
build(i, key(owners[i], x))
```

Construct `view = Runs(owners, key, build)` with a fixed tuple of integer group IDs and call `view.apply(x, n)`. Both callbacks are pure and total. The integer key includes every varying dependency of the result. All other slot data is fixed for this engine. Returned values are immutable and compared by value. Slot order and meaning must be independent of n. No callback side effects, concurrent updates or reentry. The application supplies this factorization.

In the invoice example, a national sale and a set of local sales can yield the same discount in basis points. The price is fixed per slot. In text layout, several viewport sizes give the same character count per line for a font. In transit planning, a water level selects normal service, detour or cancellation per line. These examples use simplified integer rules. A receipt that also prints the promotion source would need that source in the key.

## Why the prefix can be certified

Index the increasing positions of each group once, visiting groups in order of first appearance. A global prefix cuts a prefix out of every such list. A group's stack describes its resident values in **local** order, with the earliest run on top. Each entry holds an exclusive end rank and one decision key. The previous end is the implicit start. Beyond the last end the group is cold.

For example, after requesting eight group members at A and three at B, the runs from the front are `(3,B), (8,A)`. A request for six at A rebuilds three values and leaves all eight certified at A. Keeping only the newest group key could incorrectly reuse the five old A values on a later long B request.

For each active group, compute its current key once. Skip whole matching runs. Rebuild a differing or cold stretch only while positions are requested. Pop consumed runs. A matching run covering the cutoff keeps its original end and absorbs everything processed before it. A partly changed run keeps its old end for the untouched suffix. Push at most one new prefix, merging with an equal next run. No search for the local cutoff is needed. Either inspect the first position beyond a matching run or find the cutoff while building required values.

Inductively, each retained slot has its stored key's value. On a match the contract proves equality. Each repair writes exactly the required value. The untouched tail keeps its own evidence even across multiple short requests. Returning a fresh tuple in original slot order preserves previous answers.

**Optional admission rule.** If a group's sole run disagrees, every requested slot in it is either cold or a miss. `Guarded` builds directly into the reply for that group, preserving the old run. Its next active request must use normal admission. This favors brief excursions. The policy needs no forecast.

## Work and limits

Let Q be requests, E total returned slots, A active group visits and B builds. Assume bounded integer IDs and keys and expected constant-time dictionary and set operations. All four methods evaluate A keys. Direct and Slots scan E owners, doing one dictionary membership test and lookup per item, with A insertions. Direct builds E values. Slots checks E tags and writes a tag and value per miss. Runs builds exactly the same misses as Slots while checking keys per run.

Runs setup takes N group insertions into position lists, G group records and N empty value cells. Slots initializes two N-cell arrays. Direct retains no cache. Runs holds at most N run pairs and N result references plus its position index. Account separately for the sizes of retained values, constructing keys, and constructing or releasing results.

From empty, pushes are at most A and pops cannot exceed pushes. Each tag test either consumes a run or finishes a group, giving at most 2A tests in total. Position comparisons are bounded by B + 3A + Q for builds, active group starts, matching runs crossed, and final boundary checks. Even within a single request every popped mismatch repairs at least one slot. Each popped match leads to a repair in the next distinct run or cold tail. Thus there are at most two pops per build. Guarded adds a membership test and set update per active group, one temporary pair per deferred group and one reply overwrite per bypassed slot. Only builds outside bypass write resident cells.

All versions place E references into temporary output lists and E into result tuples. Materialization remains linear. Reuse pays against Direct when avoided builds and owner scans outweigh setup, checking bounds and tags, stack edits and retained value writes. Against Slots, compare avoided scans and tag checks with indexing, bounds and run management. Very cheap builders, little fan-out, frequent total changes, or expensive retained values favor simpler methods. If the key space is tiny and memory ample, caching several versions per slot can avoid more builds.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+. The demonstration compares complete replies. The checks include 4,096 short traces, irregular groups, lifetime and representation invariants. Counts below include cold starts. The last three columns are for Runs alone.

| Trace | Requests | E (Direct builds) | Slots and Runs builds | Guarded builds | A | Tag tests | Position tests | Push / pop |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Invoices | 48 | 68,880 | 2,372 | 2,210 | 384 | 388 | 2,768 | 20 / 12 |
| Wrapping | 32 | 16,512 | 5,120 | 5,264 | 192 | 202 | 5,332 | 46 / 40 |
| Transit | 24 | 14,720 | 6,592 | 6,656 | 96 | 132 | 6,748 | 44 / 40 |
| Alternating | 18 | 4,608 | 4,608 | 2,560 | 72 | 68 | 4,680 | 72 / 68 |
| New key twice | 16 | 4,096 | 2,048 | 3,840 | 64 | 60 | 2,112 | 32 / 28 |
| Singletons | 6 | 768 | 768 | 512 | 768 | 640 | 1,536 | 768 / 640 |
| Staircase | 65 | 2,144 | 2,112 | 1,088 | 65 | 127 | 2,271 | 64 / 63 |

Alternation saves no builds with Runs. The staircase writes descending prefixes at alternating keys, reaching 64 runs for 64 slots. When every new key appears exactly twice, deferring the first miss wastes the next reuse opportunity. The results measure work, with no elapsed-time conclusion.

## Related techniques

This combines familiar memoization by projected arguments, grouping common expressions, inverted position lists, run-length encoding, amortized stack updates and cache admission. The useful restriction is that every affected group receives a prefix assignment. Arbitrary subsets would need a different index. No novelty claim.
