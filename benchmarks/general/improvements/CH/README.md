# Covering failed snapshots by rewinding replacements

A batch contains immutable parts and whole-slot edits. Each part passes or fails a pure local test. The result has one Boolean for the initial state and one after every edit, with readiness requiring every current part to pass. An empty collection is ready. The supported tests are printable ASCII pages, nonempty integer sample blocks checked against the signed 16-bit audio range, and shift rosters checked for repeated integer identifiers within each shift.

The original deferred dictionary and the rival's dense FIFO queue both remember one failure while edits accumulate. Both retry that slot on replacement. Repeated failures in the same slot can hide a second failure that would settle the entire batch. With the edit list available up front we can choose a witness by its lifetime. This is the classical greedy interval cover applied backwards to versions whose validity must be discovered.

## From edits to intervals

Number snapshots by the number of edits already applied. Edit j creates a version first present at snapshot j + 1. Store j as its key. Initial versions use negative indices into the initial tuple. One forward pass records the latest key per slot and the key displaced by each edit. It needs no part validation.

Start at the final snapshot. Test current versions in increasing key order until one fails. A failure with key j covers every snapshot from j + 1 through the current one, or back to the beginning for a negative key. Leave those answers false. Jump to snapshot j. For example, if edit 2 introduced a failing part still present at snapshot 8, snapshots 3 through 8 are settled. Only predecessors displaced by edits 2 through 7 need consideration at snapshot 2.

The oldest failure is important for two reasons.

* All unchecked candidates started at or after that failure. They disappear on the jump. Earlier tested passes remain valid wherever those exact versions survive.
* Among the displaced predecessors, a key less than the destination identifies a version present there. Its replacement occurred during the rewind and its creation preceded the destination. Every other predecessor lived entirely within the covered interval. At most one candidate survives per slot.

These facts reestablish the same rule at the next snapshot. If every candidate passes, mark the current answer true and undo one edit. Exactly one newly exposed version needs checking. A failure covering only the current snapshot also leaves just one predecessor to inspect. The loop handles these single steps without sorting.

## What the choice guarantees

For the rightmost unsettled false snapshot, any certificate consisting of failing versions must contain an interval covering that position. Replacing its witness with the oldest active failure preserves coverage of every remaining position, since the replacement starts at least as far left. Repeating the exchange proves that the reverse scan finds a minimum number of failing witnesses. It can still spend extra tests discovering which versions pass.

In a model where each version has its own unknown pass bit, every version present in any true snapshot must also be tested. Adding the number of such distinct versions to the minimum failing cover gives the smallest certificate for that particular history. This bound assumes independent unknown bits. Equal values, shared computations or extra facts about the data could change it.

## Work and limits

For N slots and E edits the predecessor pass takes O(N + E) time. Each version occurs once among the final heads and displaced predecessors. Rewind ranges are disjoint. A range longer than N is filtered before sorting, keeping the sorting buffer at O(N). At most N + E tests occur, with O((N + E) log(N + 1)) worst-case bookkeeping for nonempty collections. The links use O(E) additional space alongside O(N) slot state and O(E + 1) output. The two forward methods need only O(N) state beyond their answers and can operate online.

Empty edit lists and single slots need no index. For apparently cheap text the implementation uses the rival's eager validity flags and error count. It checks for initial pages of at most 32 characters and also samples the first and last replacements at that threshold. Long interior pages can escape the sample. This path tests every version and has no minimum-witness guarantee. The threshold is a heuristic. Long all-ready histories, inexpensive tests and frequent sorting can favor the forward methods.

## Checked examples

The table counts calls to the part test, including initial versions. The certificate column is the bound above. Both cheap-text dispatchers check every version on the short repairs, which gives the same count as their respective general methods there.

| Input and seed | Versions | Deferred dictionary | FIFO | Reverse cover | Certificate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pages 1 | 664 | 184 | 184 | 184 | 184 |
| Pages 2 | 665 | 182 | 182 | 182 | 182 |
| Audio 1 | 653 | 304 | 311 | 241 | 236 |
| Audio 2 | 644 | 291 | 302 | 247 | 230 |
| Roster 1 | 708 | 370 | 389 | 314 | 285 |
| Roster 2 | 698 | 398 | 392 | 354 | 317 |
| Short repairs 1 and 2, each | 695 | 695 | 695 | 695 | 695 |

With three failing audio blocks and 100 alternating edits that keep both outside blocks failing, the untouched middle block certifies all 101 snapshots in one test. Both forward methods used 51. In a counterexample, 24 long passing blocks sit between two failures. Replacing each outside block once with another failure makes all 24 passes older than the final failures. The reverse cover used 26 tests and each forward method used two. Indexing, sorting, releasing storage and variable work inside each test are excluded from these counts. They do not establish elapsed speed.

A further use is validating a batch of independent spreadsheet imports after successive sheet replacements. A malformed sheet can invalidate many previews. Cross-sheet formulas, partial edits with side effects or a request for every error would require different evidence.

Run `check.py` with the original module and then the rival module as its two arguments. It checks all five public methods against independent rules and also compares the reverse scan's failing-witness count with exhaustive subset coverage on short histories.
