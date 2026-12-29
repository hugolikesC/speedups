# Reuse intermediate results in an ordered map

A preview service might round each requested width up to a whole number of
64-pixel columns, then build a label for that layout. Widths of 65 and 100
pixels both need two columns and the label `128px`. The inputs can all
differ while the second operation sees many of the same arguments.

## Choosing when to look up an answer

A lazy map supplies prepared values one at a time. For fewer than 64 inputs,
a second map finishes them directly. Longer inputs begin with a window of
16 positions. Each lookup in the window serves a real request. At a hit
rate of at least one in sixteen, the next window starts immediately and
doubles in size up to 512 positions.

When hits are scarce, the window shrinks back to 16. The spacing between
window starts grows from 63 to at most 2047 positions during a run of
misses. Each spacing falls one short of a power of two to vary which part
of a regular block gets checked. Between windows, map and islice finish
the intervening values without a Python loop or dictionary checks. Entries
survive these gaps so later windows can discover a recurring value. The
thresholds are heuristics.

## Correctness and costs

Separate dictionaries for exact integers, strings and bytes map each key
to a previous output position. The output itself is never tested, so False,
None and unhashable results work. Type identity checks exclude subclasses
and booleans. Separating text from bytes avoids cross-type comparisons,
and ordinary dictionary equality resolves collisions. The tables share a
4096-key limit and are cleared before inserting an excess key. All state
is local to one call.

Each position finishes before the next input is prepared. An explicit
next call allows callback StopIteration to be converted to RuntimeError
inside a window. Direct maps can silently truncate on that exception, so
their lengths are checked immediately. A callback KeyError propagates.

Preparation always runs. Saving expensive second-stage work can justify
the lookups, but cheap callbacks and distinct values leave little to save.
Gaps can miss entire bursts of repeats. The method also pays for building
a list and converting it to a tuple on longer jobs. Apart from those output
references, the main storage cost is the bounded set of keys and indices.
