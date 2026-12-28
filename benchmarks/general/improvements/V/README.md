# Repair separate edits in a complete state trace

A snapshot starts a deterministic machine afresh. Its answer gives the full
state after every byte. An edit near the start and another near the end can
leave almost the entire answer valid. The method looks for places to resume
using that answer **between** edits. When states stay different it can also
reuse a run after changing its output values.

## Finding the work

The original replay algorithm locates the outer changed bytes by packed XOR
and uses the preceding output as a checkpoint. The independent competitor
adds whole snapshot memoization, table transitions, a stock offset test and
a carry scan for lights. This implementation uses those ideas with three
changes to what counts as reusable work.

1. Group events with the same transition for every incoming state. A letter
   and a space advance the cursor identically. All stock decreases of at
   least 24 force zero. All readings from 88 through 167 preserve light
   mode. The lookup table has 4, 49 and 3 event classes respectively.
   A memo hit on the class string restores both its packed input and its
   immutable answer. A single changed class may still leave the actual
   state unchanged, in which case the old answer also suffices.
2. For equal lengths, a nonzero XOR byte marks exactly one changed event.
   Inside a wide change, split at every run of at least 16 zero bytes.
   Shorter gaps stay in the replay. After each edit region, stop replay
   at the first matching state in or immediately before the equal run.
   By induction, equal states followed by equal events give identical
   outputs up to the next edit. The next region starts from the repaired
   trace, including any difference that persisted through the entire gap.
3. On a length change, align the packed strings first at their beginnings,
   then at their ends. Keep the common prefix and the longest common suffix
   disjoint from it in both strings. The lengths cap both comparisons even
   when zero bytes disappear in integer conversion. Splice the old suffix
   into its new position and compare against its original entering state.
   A deletion can require propagation even with zero new events to replay.

## When two states stay apart

Try eight ordinary steps after a change. With at least 32 events still to
go, test whether a constant offset can be carried through the gap. Process
the valid prefix in bulk, replay at the first failed test and try again.

* For stock, an old output strictly between 0 and 24 proves the addition
  was exact. Adding the incoming offset to that output is therefore exact
  if the result lies in 0 through 24. A byte translation marks every
  unproved position with 255. The first marker ends the valid prefix.
  A later clip no longer disqualifies the entire earlier run.
* Cursor advances commute with any rotation modulo 128. A tab also commutes
  with rotations divisible by eight because it discards the low three bits
  after adding eight. Stop before other operations. In particular, a
  backspace at zero can invalidate a rotation.
* Neutral light readings preserve either state, so a constant fill works.
  For a cold light scan or a wide change without a long gap, add 254 to
  each base-256 digit in one integer addition. With event codes 0, 1 and 2
  for dim, hold and bright, the outgoing carry is exactly the new state.
  Only the wrapped sums 0 and 1 indicate a carry.

These proofs require the stated transitions. Splitting at equal runs and
joining on complete state generalize to other deterministic processors.
For example, a syntax highlighter could reuse the token history between
two edits once its lexical state matches again. It would need to store
pending escapes and nesting information if the displayed color hides them.

## Counted example and limits

The distinct-middle check uses two 254-byte snapshots per machine. Change
events 0 and 253, with an unchanged reset at 1. On the second snapshot the
repair evaluates events 0, 1 and 253. Direct and outer-span replay evaluate
254. The 32-byte block memo evaluates 62, from the first and last blocks.
The independent competitor evaluates 254 stock or cursor transitions, or
processes 254 light digits in bulk. The first snapshot covers all 254
events for every method in this example. Three scalar transitions still
require classification, lookup, packing, difference discovery and copying
a complete answer. A bulk digit and a Python transition have different
costs. These counts imply no timing result.

Even this pattern can favor the block memo. In the isolated-edits stock
check the middle is all zero movements. The six middle blocks share one
entering state and content. Across the first two snapshots that memo
evaluates 94 + 62 events, against 254 + 3 for this method. Frequent
backspaces can repeatedly interrupt rotation, and dense edits can make
the direct loop or the competitor's light addition preferable.

Tables are built inside each call. A changed snapshot takes linear work
in the combined lengths under ordinary dictionary costs. The first guard
probe may cover the full gap once. After failure the next probe starts at
64 bytes and grows only by doubling after success. Each larger failed
probe thus costs at most twice its preceding successful run. The cutoffs
are heuristics. In addition to returned answers, the memo stores class
strings and packed integers proportional to the total distinct canonical
input size, plus one record per key. Temporary buffers take linear space
in the largest snapshot. No data survives a call in a cache.

Run `python3 -B check.py TRIAL.py COMPETITOR.py` with the two reviewed
source files on Python 3.10 or later. The checks compare complete ordered
byte strings, exact types and retained replies.
