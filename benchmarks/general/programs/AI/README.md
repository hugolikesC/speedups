# Reuse stream processing after local edits

Each job is a pair `(operation, streams)`. Each stream is a complete byte
string starting from the same initial state. Return one result per stream
in input order, including duplicates. All three implementations accept
empty batches, empty streams and unequal lengths.

* **Queue** (`queue`). A byte's high nibble is the gap since the previous
  arrival. Its low nibble plus one is service time at a single FIFO server.
  Report total time spent waiting and unfinished work just after the last
  arrival. For `b"\x02\x10"` the second job arrives one tick into a
  three-tick service, waits two ticks and adds one tick. The result is
  `(2, 3)`.
* **Paragraph** (`wrap`). Positive bytes give word widths. Use one space
  between words on a line and wrap greedily at 72 columns. A zero forces
  a line break. An oversized word occupies its own line. Report the number
  of breaks and final column.
* **Raster** (`pack`). Emit the full byte string of run-length and color
  pairs, splitting runs at 255. A run of 25 identical pixels crosses a
  block boundary but emits just one pair.

The first three batches edit isolated positions in service schedules, word
widths and raster strips. The fourth uses independent, congested schedules.
All inputs are generated locally from the supplied seed.

## Algorithms

`direct` runs each stream once. `strong` groups exact duplicates, processes
the longest common prefix once, then processes each distinct middle. It
reuses the nonoverlapping common suffix for equal incoming states. It finds
the shared ends using lexicographic extrema in forward and reverse order.

`optimized` keeps a local table keyed by **incoming state and the next 24
bytes** (or a shorter final block). Each value contains the outgoing state
and that block's contribution. Equal keys imply equal transitions, even if
earlier bytes and accumulated outputs differ. Induction over the blocks
therefore gives the same result as a complete pass. A queue can drain, a
paragraph can restart and a pending run can change color, letting histories
that differed earlier share work again.

The queue carries only unfinished work, the paragraph only its column and
the encoder only the pending color and length. Contributions add for the
first two tasks. Encoded fragments concatenate in order and the final
pending run is flushed exactly once.

The table clears before admitting a 257th distinct entry. After three
probed streams without a hit the next five streams run directly. The
policy then retries. This limits repeated probing on unrelated data but
can miss a switch back to repeated work. Insertions that shift alignment
and state that never converges also reduce reuse.

## Costs and checks

For B input bytes and N streams, direct takes O(B + N) time. Both dictionary
methods take O(B + N) expected time under ordinary hashing costs. Strong
also builds reversed suffixes and a map of distinct streams.
The block method copies and hashes each probed
slice and builds a key per lookup. Only misses and bypasses execute the
inner byte loop. The table bounds retained transitions, with temporary
fragments for the current stream and the ordered answers stored separately.
Every call starts fresh. A useful saving requires avoided byte processing
to cover slice creation, lookups, insertions, clearing and assembly.

Run `python3 -B check.py` with Python 3.10+ from this directory. Checks
include both workload seeds, independent reference implementations,
exhaustive short streams, varying lengths, run boundaries, cache resets
and saved answers.
