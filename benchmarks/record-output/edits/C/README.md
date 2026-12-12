# Full JSON snapshots from edit notifications

Run `python3 -B -bb check.py` with Python 3.10 or later. The implementation
uses only the standard library. Start each independent stream with `make()`.

```python
from candidate import make

encoder = make()
items = [1]
assert encoder.apply({"z": items, "a": False}, ()) == b'[["a",false],["z",[1]]]\n'
items.append(2)
assert encoder.apply({}, ("a",)) == b'[["z",[1]]]\n'
assert encoder.apply({"z": items}, ("z", "z")) == b'[["z",[1,2]]]\n'
assert encoder.apply({}, ("z",)) == b'[]\n'
```

Each call deletes the names in the tuple if present, then applies all
writes in the dictionary. The result is the full array of name and value
pairs, sorted by raw Unicode name, encoded as compact ASCII JSON with one
final LF. The caller must report every edit. The encoder keeps no caller
containers. Later mutations require another write. Old answers remain valid.

Names and object keys are strings, including empty names and lone surrogates.
Payloads are acyclic JSON trees of depth at most 32 using plain dictionaries
and lists, strings, booleans, integers of magnitude at most 10¹⁸ and `None`.
Object insertion order matters. Floats are outside this domain.

## Choosing the work

* A complete replacement gets one bulk dump. Every old name must be present
  in the union of deleted and written names. Counts alone cannot prove that.
  The encoder keeps sorted raw names and answer bytes. Splitting into rows
  waits until the first partial update.
* Small edits use ordered pages of about 32 rows. Binary search finds each
  page using its old upper bound. New keys require sorting only the affected
  pages. Cached chunks survive local splits and empty-page removal. A large
  shrink or low occupancy triggers repacking.
* Broad edits use one sorted dictionary. At least four writes and roughly
  one write per page trigger this path, or three per page with deletions.
  A large flat table stays flat for one further light frame so alternating
  bursts and single edits avoid repeated indexing.

## Recovering exact rows

Between rows the bytes include `],["`. This pattern cannot overlap itself.
For *n* rows there are *n* − 1 true occurrences. One more occurrence, even
inside a string or nested array, makes the split ambiguous.

On ambiguity the standard JSON parser locates each row's end. Only the byte
offsets are used. Slicing the original bytes preserves dictionary order and
even distinct keys with identical JSON escapes. Later batches of three or
more writes can temporarily interleave nulls to use `],null,["` instead.
The same count check and offset fallback apply to that pattern. Temporary
separators never appear in the answer.

## Costs and limits

A warm single edit looks up one page and ordinarily rebuilds just its chunk.
A changed answer still requires copying all output bytes. Full replacements,
indexing and repacking can touch every key. A broad insertion can sort the
whole table. Ambiguous input can require parsing a full batch. Tiny tables
and frequent changes of strategy can favour simpler implementations.

Retained space is linear in the live names and output size. In paged mode
the row fragments, page chunks and most recent answer can together hold
roughly three copies of the content. Tests compare against full serialization
of independently copied state and cover caller mutation, overlapping edits,
Unicode collisions, both boundary patterns and changes of strategy.
