# Reuse an interval one endpoint at a time

Suppose requests alternate between several start positions and several
end positions around the same boundary. A cache keyed by both endpoints
can miss on every combination. With a fixed incoming state, a stateless
scan can instead learn one left result per start and one right result per
end. Combining any two previously learned sides takes a single ordered
join, even when the exact interval is new.

## Interface and assumptions

Call `candidate.make(base, items, scan, join, identity, width=128, states=1)`.
The supplied base class is unused. The engine exposes `query`, `repeat`,
`replace` and `clear` for valid, sequential calls. It assumes the interval
contract, including immutable values, deterministic callbacks, an associative
join with a two-sided identity and exact agreement between split and direct
scans. It skips input checks and reentry protection. Only positions, lengths
and states enter cache keys.

## Directional summaries

This is a lazy variation of a disjoint sparse table. A page has one quarter
of the requested width, rounded down with a minimum of one item. Ranges
shorter than two pages use the scanner. For longer ranges the highest
differing bit of the first and last occupied page numbers picks the
midpoint of their smallest common dyadic region. It always falls strictly
inside the request.

Each midpoint owns two dictionaries. A left entry summarizes the requested
start through the midpoint. A right entry summarizes the midpoint through
the requested end. Each key includes the state **entering its own side**
when there are multiple states. The left result supplies the right input.
This permits arbitrary state changes and noncommutative contributions.

A new side costs one scan. On a later miss, the engine learns intermediate
page boundaries. On the left it travels forward to determine states until
reaching an existing suffix or the midpoint. It then prepends the saved
pieces in reverse traversal order. On the right it seeks a shorter cached
prefix with the same incoming state, then extends it forward. Whole pages
can serve several midpoints. Partial pages are scanned at their absolute
offsets. The split law proves each extension and the final join.

## Edits and repetitions

A write retires exact range replies, powers at the edited position and the
affected page. At each scale only one midpoint side can contain that page.
Dropping that side also drops all its incoming states. Editing at least half
the pages discards the whole directional index. A separate balanced fold
handles stateless whole-array queries after edits. Its leaves cover twice
the supplied width. An edit invalidates the corresponding leaf and ancestor
path so untouched siblings can be reused.

Repetitions use base 16. Each nonzero digit times its place value is built
from ordered powers of the same item at its original index. The second piece
always starts in the state returned by the first. A 63-bit count needs at
most 16 such pieces once those summaries are available. A cold call can
require O(S log(count + 1)) work for S possible states, excluding callback
costs. Zero length preserves the incoming state and identity.

## Costs and limits

A cold interval can scan every item. Building page summaries costs work
linear in the number of pages crossed plus the scans and joins. With both
sides available a new interval takes expected constant dictionary work and
one join. For B pages the engine retains at most max(8192, 8B) page and
side entries and max(16384, 64S) repetition entries between calls. Each
pool resets on overflow. There are also at most 256 exact ranges and an
O(B) editable tree. Entry counts exclude the sizes of opaque contributions.

Edits can discard many endpoints even if the changed row lies outside the
current request. Finding affected sides takes O(log(B + 1)) per dirty page
plus release costs. Distinct incoming states, many new endpoints, expensive
joins and little reuse can erase the savings.

## Untimed checks

Run `python3 -B check.py path/to/interval.py`. The checks include stateful,
order-sensitive traces, opaque values, duplicate writes, saved replies and
counts through 2⁶³ − 1. The following callback counts include cold calls on
4,096 integers with width 128. Each cell gives input positions, scanner
calls and joins, respectively.

| Requests | Original evaluator | Endpoint evaluator |
| --- | --- | --- |
| All 256 combinations of 16 nearby starts and 16 nearby ends | 39,168 / 538 / 1,806 | 7,744 / 144 / 396 |
| Two disjoint intervals | 3,796 / 2 / 0 | 3,796 / 4 / 2 |
| Whole range then trim one item at each end | 8,190 / 33 / 31 | 8,190 / 130 / 128 |

The last case pays to build both sets of page summaries and stops before
using them again. The counts exclude dictionary, slicing and allocation
costs. They describe these request sequences only.
