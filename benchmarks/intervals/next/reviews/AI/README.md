# Differential checks for editable document layout

Run `python3 -B audit.py interval.py candidate.py` with the two reviewed
source paths in that order. The script loads executable Python and assumes
both files are trusted.

Each trace runs against both engines and an independent list model. Each
write updates the model in input order. Reads are checked immediately and
again at the end using the saved reply objects. The checks cover exact
pair and payload types, plain integer states and the return value of each
mutator. The immutable boxes used for items and nonempty contributions
reject hashing, comparison, iteration, indexing and truth tests.

## Text flow

A line holds 19 columns. A glyph that would overflow starts a new line.
The summary records glyph count, wrap count, the sum of relative wrap
positions and the absolute source positions of the first and last wraps.
Appending a span shifts each of its wraps by the preceding length. The
oracle lists breaks directly using the remaining space on each line.
For one repeated glyph the break positions form an arithmetic progression.
The oracle sums it exactly, checking the formula by enumeration for calls
up to 100 copies.

The trace varies all 20 initial columns over 897 monospaced glyphs and
repeats 205 distinct positions. These requests exercise cache turnover.
Changing glyph widths then tests overlapping reads and duplicate writes.
At width five and initial column two, the transition visits columns
2, 7, 12, 17, 5, 10, 15 and 5. Requests for short prefixes, cycle tails
and up to 2⁶³ − 1 copies share this history before the width changes again.

## Hidden style changes

The final explicit style in a range wins. A later override can leave the
same object visible through many changes to earlier styles. With 399 items
and block width 83, the trace edits both sides of 16-item boundaries in
the first and clipped final blocks. It removes the overrides in reverse
position order so a skipped internal repair can become visible. A forward
pass through the current slice supplies the expected style.

A dense batch and a partial read exercise different invalidation paths.
After clearing, 512 distinct queries fill the exact reply table. Another
change forces a reread of a stale entry. The next batch contains 32 edits
starting at position two, just outside [1, 2) and inside [1, 3). The next
write crosses the journal limit. Saved replies must survive both events.

## Observations and limits

Both engines matched the oracle on every call and saved reply. Counts are
per engine. A replacement batch counts as one call.

| Trace | Query | Repeat | Replace | Clear | Calls | Saved replies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Text flow | 58 | 237 | 13 | 5 | 313 | 295 |
| Style overrides | 565 | 2 | 44 | 2 | 613 | 567 |

These tests cover two specific transition rules. They cannot establish
correctness for all associative reductions. They check observable answers
only. For example, many initial states can keep separate prefixes for
overlapping walks, and losing those prefixes can require repeated scans.
The checks place no bound on memory usage or the cost of rebuilding them.
