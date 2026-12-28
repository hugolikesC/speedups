# Stop repairs at matching states and unchanged contributions

This evaluator accepts the valid calls of the editable interval API. It
keeps one execution path for the array and separate doubling tables for
repeated positions. It assumes pure deterministic callbacks, immutable
inputs and contributions, integer states, correct absolute offsets and
the ordered split law. It omits argument validation and reentry checks.

## Three reasons to stop work

1. **State agreement.** Store each block's outgoing state separately from
   its contribution. Visit edited blocks from left to right. If the new
   state differs, rescan the next block even when its items are unchanged.
   At agreement, jump to the next edit. A change to the initial state
   starts this process at block zero.
2. **Object identity.** Group adjacent contributions four at a time, save
   the prefixes within each group and repeat on the group totals. Update
   only affected prefixes. When a new prefix is the same immutable object
   as the previous one, later unchanged children must give equivalent
   results. Jump to the next changed child. Only a changed group total
   reaches its parent. Fresh objects with equal contents simply miss
   this shortcut. Neither contents nor callback internals are examined.
3. **One recurring edit.** In a stateless block, the second repair at a
   single recurring position stores summaries on both sides of that
   position. Subsequent edits there scan one item. Combine it with the
   longer neighbor first, respecting order. If that partial result is the
   previous object, the unchanged second neighbor certifies the old block
   result. An edit elsewhere in the block retires these summaries.

Each certificate applies only to the path it proves. A restored state does
not excuse skipping a changed contribution. An unchanged contribution does
not excuse skipping a new outgoing state.

## Costs and limits

Blocks use half the nominal width rounded down, at least one item. Misses
shorter than twice the nominal width scan directly. A long whole-array
query builds the tree. Stateless long misses can also trigger construction
when their cumulative length reaches the array length. Touching at least
half the blocks drops the index and serves the next long miss directly.

With B blocks, construction reads n items and makes B−1 joins. Group
prefixes, states and cut summaries use O(B) references. A repair sorts d
distinct dirty block numbers, replays r blocks and uses at most three
joins per changed group per level, O(min(B, r log(B+1))) overall, plus
at most two joins per admitted point edit. State changes can force a full
replay. A range follows the cached path only if its incoming state agrees
at the first full block. With agreement it needs two partial edges at most
and O(log(B+1)) joins. Otherwise it scans the unmatched remainder.

Replacements commit in order and coalesce by block before repair. The first
actual write copies the tuple into a list. Every write drops up to 256
recent range answers and retires repeated powers for its position.
Contributions can be large, so reference counts alone do not bound bytes.
Frequent dense changes, scattered edits, cheap scans and callbacks that
always allocate fresh outputs can erase the benefit.

## Repeated positions

Store powers of two lazily per position and reached input state. The right
half always starts in the state emitted by the left half. If doubling yields
the same outgoing state and the identical contribution object, appending
another piece of the original length must preserve both again. By induction
that pair also covers every larger power needed in the call. Otherwise use
ordinary ordered doubling. A warm repetition uses O(log(count+1)) lookups
and joins, a cold one at most O(S log(count+1)) node work for S states.

There are at most 63 powers per reached position and state, and up to 32
exact replies per retained position. The evaluator drops the repetition
cache above max(256, 2S) position-state rows after a call. One call can add
at most S such rows. Clearing the evaluator retains the current items only.

## Small check

Run `python3 -B check.py /path/to/interval.py`. The script checks mixed edits,
absolute offsets, opaque values, noncommutative joins, retained results,
clipped blocks, all subranges of a short array and large repetition counts.

The counting example starts with integers 0 through 4095 at nominal width
128. It asks for the minimum over the whole array, then replaces position
104 with successively larger values and asks again after each of 16 edits.
The join returns the winning operand. Counts include initial evaluation.

| Evaluator | Positions scanned | Scan calls | Joins |
| --- | ---: | ---: | ---: |
| Reference | 10,112 | 48 | 106 |
| Candidate | 4,238 | 82 | 81 |

After two repairs at this position, each subsequent edit needs one item
scan and one join. The example also shows the extra cold calls. Counts omit
slicing, sorting, allocations, cleanup and the cost per callback. This
pattern need not hold on other reductions. In the adverse two-state test,
changing only the first item flips every boundary state and forces all 513
positions to be scanned again despite identical contributions.
