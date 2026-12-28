# Incremental updates to an ordered chain of byte maps

An edit to a timeline often lands near the previous edit. Keep the operation
before the edit and the operation after it as two lookup tables. Moving the
edit point by one position changes just one stored boundary. Use a balanced
tree instead if long jumps consume a fixed budget. The method observes only
the current edit and prior work.

## Inputs and answers

`cases(seed)` returns four jobs for `direct`, `strong` and `optimized`. Each
job is `(kind, rules, timeline, source, edits)`. The nonempty timeline holds
zero-based rule numbers. Each `(position, new_rule, key)` permanently replaces
one entry before the next answer. Apply the revised timeline from the start
to the specified input each time. Return all answers as an ordered tuple.

* **Palette animation** uses rules `(lo, hi, shift)` rotating indices in
  [lo, hi) by shift modulo the interval length. Endpoints lie between 0
  and 256, with 0 ≤ shift < hi − lo. Source is a byte string of pixels.
  Each answer is the whole rendered image. Key is unused. The fourth job
  revisits this application with scattered edits.
* **Depot transfers** use rules `(origin, destination)` moving all loads at
  one depot to another. Start with one load at each of 256 depots. Return
  the number reaching depot key and the lowest contributing origin, or
  −1 for the second field if none arrives.
* **Battery scheduling** adds an integer in [−255, 255] at each step,
  clamping after each addition to [0, 255]. Return the final level given
  starting level key. This and transfers use a null source.

For example, a transfer from 1 to 2 followed by 2 to 3 sends loads from
origins 1, 2 and 3 to depot 3. Replacing the first move with 1 to 4 removes
origin 1 from that group.

```python
from trial import optimized

job = ("transfer", ((1, 2), (2, 3), (1, 4)), (0, 1), None,
       ((0, 0, 3), (0, 2, 3)))
assert optimized(job) == ((3, 1), (2, 2))
```

## Implementation and tradeoffs

All methods compile raw rules inside the call. Direct replay uses native
image translations, single-byte replacements for transfers, and scalar
lookups for charge. The strong control builds a balanced segment tree.
It stops updating when a product is unchanged. For charge it retains up to
eight ordered subtree roots and looks up a single level through them.

A map stores its 256 outputs as bytes. Applying A then B is
`A.translate(B)`, including for many-to-one rules. At edit position p,
boundary p maps the prefix before p and boundary p+1 maps the suffix after
p. The remaining boundaries store successively shorter prefixes to the left
and shorter suffixes to the right. Crossing a boundary folds in the latest
rule on the side being left. A full result takes two compositions and also
supplies the next prefix on a forward move. A scalar result takes three
lookups. No inverse is needed.

For n steps, setup takes n−1 compositions after rule compilation on the
first nonempty stream. A move of distance d takes at most d more. Each move
spends max(0, d − floor(log2 n)) from an initial budget n. Before overspending,
discard the boundary array and build the strong control from the current
timeline. It processes the triggering edit and the rest. This limits extra
movement work to n plus floor(log2 n) per edit. Scattered edits can cost
both initial builds. Repeated no-op edits also favor the tree.

Both indexes need O(256 × (rules + n)) bytes of map data plus references
and output storage. A composition processes 256 entries. Final rendering
still processes every pixel, and terminal reports scan at most 256 entries
per count or search. The method suits small deterministic state spaces,
point edits and ordered composition. Large state spaces, independent edit
locations and very large outputs can erase its benefit.

Run `python3 -B check.py` here with CPython 3.10+. Checks cover both seeds,
non-power-of-two lengths, clamping, noninvertible transfers, empty edit
streams and jumps across the fallback threshold. The script counts table
compositions including setup and fallback. Direct steps are different
operations, so the counts alone do not imply elapsed-time ratios.
