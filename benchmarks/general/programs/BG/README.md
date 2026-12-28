# Reusing ordered computations across edits

A preview may change even when much of the input has survived an edit.
A surviving piece can reuse its previous computation whenever it receives
the same entering state. Keeping several transitions also covers a state
that returns after intervening revisions.

## Job contract

Each runner accepts `(operation, initial_state, items, requests)`. Items
and requests are tuples. A request `(at, drop, put, read)` replaces
`items[at:at+drop]` with tuple `put` at valid **current** positions. When
`read` is true, fold the whole resulting sequence from the initial state
and emit its final state. Return `(tuple_of_replies, final_items)`. The
runners process requests in order, including repeated reads, hidden edits,
duplicate items and a possible unobserved tail.

The three operations use immutable tuple states and ordered inputs.

- `fields` previews the cursor in a comma-delimited row of ASCII characters.
  State holds quote mode, pending escape, one-based field number and current
  decoded width. Backslash escapes one character. Unescaped quotes toggle
  quoting. An unquoted, unescaped comma starts a new field.
- `stock` tracks available and missed units. A nonnegative integer adds
  stock. A negative order must ship in full or its entire size counts as
  missed, leaving available stock unchanged.
- `pixel` composites successive RGBA strokes over an opaque RGB pixel.
  Channels and alpha are integers from 0 to 255. Each channel becomes
  `(old*(255-alpha) + paint*alpha + 127) // 255` at **each** stroke.

The generated jobs revise import headers, correct opening inventory while
adding orders, and change an early paint color while adding strokes. The
fourth job inserts deliveries at scattered positions in a stock ledger.
It stresses fragmentation and changing entry states.

## Comparison and limits

`direct` splices a list and uses a tight full loop per changed preview.
`strong` splits a sequence into immutable pieces at edit boundaries. It
remembers each piece's most recent entering and exiting states. `optimized`
uses the same indexing and loops, adding a dictionary of up to eight
transitions on pieces of at least 24 items. A ninth distinct entry clears
that dictionary before insertion. Both indexed versions join small
neighbors when the result stays below 24 items. These are fixed heuristics.
All three reuse an unchanged reply and start each job from scratch.

Editing inside a piece discards its cached transitions. Inserting before
it can change its position without changing its contents. A hit requires
equal entering states, which determine all subsequent transitions through
that piece. This argument requires a deterministic fold with all relevant
history in the state. Include position in the state if it affects behavior.
There is no assumption that operations commute or can be reassociated.

With N live items and P pieces, an indexed splice costs O(P) to find and
shift pieces plus any tuple copying for splits and joins, up to O(N).
A changed preview visits P pieces and evaluates only the items in misses.
The direct list may shift O(N) references and its changed preview always
visits N items. Final materialization costs O(N) for all runners. For
bounded states the indexed methods use O(N + P) live storage plus outputs.
Hashing, cache insertion, eviction, copying and extra Python loops can
outweigh the saved work on fragmented data or on a stream of new states.

## Example and checks

From this directory run `python3 -B check.py` with Python 3.10 or later.
The checks use an independent replay, two seeds, arbitrary splices,
empty sequences, cache turnover and saved replies across calls.

```python
from trial import optimized

job = ('stock', (0, 0), (3, -4, 3),
       ((0, 0, (), True), (0, 0, (2,), True), (1, 1, (), True),
        (0, 3, (), False)))
assert optimized(job) == (((6, 4), (4, 0), (5, 4)), ())
```
