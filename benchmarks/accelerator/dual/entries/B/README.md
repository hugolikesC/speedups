# Reusing the last intermediate value

`run(prepare, finish, items)` returns a tuple in input order. Both stages must
be deterministic, with immutable values and no dependence on object identity.

Suppose `prepare` extracts a filename extension and `finish` uppercases it.
For `("a.pdf", "b.pdf", "a.pdf", "c.svg", "d.pdf")` the answer is
`("PDF", "PDF", "PDF", "SVG", "PDF")`. The second file shares the previous
extension. The third repeats the first name. The fifth brings back an older
extension. The example in `check.py` verifies four calls to `prepare` and two
to `finish`, compared with five each for direct evaluation.

## How reuse works

- A dictionary maps input keys straight to completed answers. On a miss,
  preparation and any required finishing happen before the next item.
- A second lookup first compares the prepared key with the last eligible
  key of the selected type. A single run needs only that key and its answer.
  The first change starts a dictionary for older matches. Its initial limit
  is 64 keys. A nonconsecutive hit allows the limit to double when full.
  Without that evidence, or at 4096 keys, the next insertion clears the
  history and restores the initial limit. The last key is already included.
- The first input miss at or beyond row 64 triggers a review. With input
  hits in the window, the next review is due in up to 4096 more rows.
  Otherwise the input table retires. If neither stage had a hit in that
  window, the rest runs directly. The input table also clears before a
  4097th distinct key. Both tables are local to one call.

Each stage independently selects its first exact `int`, `str` or `bytes` type.
Other types bypass that lookup, so subclasses and arbitrary objects supply
no hashing or equality operations. Text and bytes never share a table.
An internal sentinel distinguishes a miss from any answer. Callback errors
propagate, with `StopIteration` converted to `RuntimeError`.

Small or mostly distinct batches pay for discovery. Late repeats, other
types and long reuse distances can miss. Large keys can still consume
substantial memory, and colliding integer hashes can make lookups expensive.
The key limits leave the size of each key unrestricted.

Run `python3 -B -S -bb check.py` from this directory with CPython 3.10+.
