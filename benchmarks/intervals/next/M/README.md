# Certifying when edited regions can be skipped

`make(base, items, scan, join, identity, *, width=128, states=1)` supplies
`query`, `repeat`, `replace` and `clear` for trusted interval inputs. Width
and state count are keyword arguments. The implementation uses the scan
and ordered monoid laws directly. The base class is needed only by the
checker. There is no validation layer or cache reporting API.

## Editable intervals

The first long request scans directly. Up to 64 exact requests are retained.
An edit invalidates a reply only when it changes a position inside that
interval. Asking again for an invalidated range of at least two page widths
creates a tree for that range and incoming state. One such tree is active at
a time. Duplicate writes use their last value. Only object identity permits
skipping a replacement.

Each page records its incoming state, outgoing state and contribution. When
an edited page changes its outgoing state, repair continues into the next
page until states agree again. An unchanged page can reuse a previous
answer for the new incoming state. Changed products propagate up the tree
until the old outgoing state and the identical contribution object recur.

### A stronger certificate

When the root remains unchanged, look for a proper subtree producing that
very same object `c`. Starting at that subtree, check each page to the left
for `join(x, c) is c` and each page to the right for `join(c, x) is c`.
A group disappearing in one join would not prove that its individual pages
disappear. For example, positive and negative totals can cancel.

If every test passes, the inner subtree is a witness. By associativity,
folding outwards in order preserves `c` at every step. The recorded states
make the page scans consecutive. After scattered edits outside the witness,
only the touched pieces need new tests. Split each such piece in half when
possible, scan from its saved state, check the final state and verify each
half separately. Record the middle state on success. Thus the same argument
works for the finer partition. No contribution equality or inspection is
needed. If a check fails or the witness changes, repair every affected page
since the last tree repair, including earlier certified edits.

After at most `ceil(log2(width))` successful splits along a path, another
change at that position needs just one item scan and one absorption test.
For a stable witness each depth of splitting reads at most one interval's
worth of items. Sorting edits, finding boundaries and inserting cuts in
lists still cost work. The tree uses linear page storage, up to one boundary
per item, and at most the larger of 4,096 and the page count in alternate
state replies. Fresh result objects can prevent certification. A broken
certificate or a changed state that propagates far can require a full scan.

## Other requests

For overlapping stateless intervals, grow suffixes and prefixes outwards
from binary midpoints between aligned pages. The highest differing bit of
the first and last full page selects the midpoint. Two disjoint summaries
and at most two raw edges suffice once built. Edits truncate only the
affected sides from the changed pages outwards. Storage can reach
`O(B log(B+1))` references for `B` pages. Unrelated stateful queries can
require fresh scans.

Repetition caches short binary jumps at the original offset. Above twice
the state count `S`, follow transitions until a state recurs. Compose the
prefix, powers of the cycle product starting at that exact entry state,
then the remaining steps. Different rotations can give different products.
A cold run of length `m` takes `O(S + log(m+1))` callback operations.
The repeat cache retains up to `max(16384, 128*S)` entries between calls.
These bounds count summaries, whose individual sizes depend on the caller.

## Checks

Run `python3 -B check.py path/to/interval.py` with a trusted reference.
Tests include opaque values, ordered products, offsets, retained replies,
a closed-form check of a three-state cycle and failures of absorption.
The figures count items passed to scans and calls to join, including setup.

| Stream | Reference items | Candidate items | Reference joins | Candidate joins |
| --- | ---: | ---: | ---: | ---: |
| Scattered edits, one state | 16,256 | 5,569 | 1,495 | 594 |
| Scattered edits, five states | 19,200 | 8,257 | 1,574 | 656 |
| Overlapping ranges | 5,182 | 5,182 | 514 | 458 |
| Propagating state changes | 16,416 | 16,416 | 447 | 504 |
| Long repetitions | 61 | 61 | 2,994 | 293 |

The scattered streams revisit eight neighborhoods before disturbing the
winner. In the adverse stream a change near the start shifts downstream
states. Reusing page scans still leaves 57 additional joins. These counts
exclude interpreter overhead, allocation, invalidation and result sizes.
