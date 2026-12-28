# Watching a sufficient set of inputs

After each single-cell edit, does **any** candidate satisfy a predicate?
The payload is `(kind, initial_cells, candidates, edits)`. Each edit is a
pair `(index, replacement)`. Apply it before answering, including repeated
writes. Return a tuple of Booleans in edit order. There is no initial reply.

* **Automaton.** Start at state zero for each byte word. A symbol from 0
  through 15 takes state s to cell `16*s + symbol`. Odd final states accept.
  The adverse job edits the same few transitions of a tiny machine.
* **Schedule.** A plan lists `(job, release, deadline)` triples. Run from time
  zero in order, waiting for each release and adding the current nonnegative
  job duration. Every finish must be at or before its deadline. The generated
  plans share a preparation step.
* **Coverage.** A nonempty ring lists vertex indices into integer coordinate
  pairs. Close the ring and count intersections with the positive horizontal
  ray from the origin. An edge counts if exactly one endpoint has positive
  y and its intersection has strictly positive x. Odd parity means coverage.
  This convention also defines answers on boundaries.

```python
from trial import direct, strong, optimized

job = ("schedule", (2, 3), (((0, 0, 3), (1, 1, 5)),),
       ((0, 2), (1, 4), (0, 1)))
assert direct(job) == strong(job) == optimized(job) == (True, False, True)
```

## Reusing a proof

Direct scans in order and stops on success. Strong tries the last successful
candidate first, then searches the others if needed. Optimized learns a
set of indices while making a retry that strong would perform anyway.
A successful retry certifies the answer with just that candidate's reads.
When there was no winner, a second unsuccessful search certifies the
negative answer with the union of every candidate's reads. A newly found
winner is used as a hint until a retry succeeds.

Each edit probes the current set. If the key is absent, the same reads
produce the same values and therefore the same branches and subsequent
addresses, including indirect transitions. The proof remains valid.
A write to a watched key discards the set, even on a same-value write.
If a set expires before saving a query, the next twelve edits including
the current one use the strong strategy without recording.

The argument requires pure deterministic tests, fixed candidates, immutable
cell values, canonical nonnegative indices, and all changing inputs read
through the indexed view. A witness suffices for existence. An earlier
candidate could change the first matching index without touching the witness.

Each call copies N cell references and materializes E replies for E edits.
A hit costs one update and expected constant-time membership work. A miss
can cost a full scan. Tracing adds one set insertion attempt per recorded
read and up to O(N) retained indices, including the cost of clearing them
on invalidation. Small tests, heavy overlap and frequent changes can favor
the simpler controls. Specialized incremental geometry or scheduling
algorithms can exploit structure beyond this generic interface.

Run `python3 -B check.py` here. It checks both seeds, independent reference
answers, boundary geometry, changed indirect reads, repeated writes,
empty jobs and retained outputs.
