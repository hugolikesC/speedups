# Public transport bulletins

A shuttle sign and a concourse screen publish complete JSON snapshots for a
fictional interchange. Every reply differs from the last. On the concourse
screen, setting aside the live clock exposes a useful pattern of repeats.

Run `python3 -B -bb check.py` with the Python 3.10+ standard library.

```python
from stream import cases

names, frames, factory = cases(1)["concourse-notices"]
writer = factory(names)
replies = [writer.encode(values) for values in frames]
```

Both writers require distinct labels sorted by the original Python strings.
They escape those labels once. Each reply contains a compact array of name
and value pairs as ASCII bytes with one final newline. The writers rely on
the following input constraints. Strings have at most 2,048 code points and
integers are plain Python integers from −10¹⁸ through 10¹⁸.

## Shuttle sign

A single sign rotates among the next three event shuttles, showing one for
ten seconds at a time. It crosses midnight, adds final calls and moves past
departed trips. All seven fields change between consecutive frames.

The first six fields are bay, clock, departure time, destination, line and
notice. They use printable ASCII from U+0020 through U+007E except double
quote and backslash. The sign preserves padding on the 20-cell destination
and 64-cell notice. The last field is an integer countdown in seconds.

The writer builds the label separators once, then inserts all seven values
with a single formatted string and encodes it. This skips string escaping
only because the display alphabet is restricted upstream.

## Concourse notices

The first field is a clock from the same restricted alphabet. Each of three
rows gives English, French and Japanese text, a priority and a line code.
A station-wide notice has a null line code. The station name comes last.
After the clock the writer accepts arbitrary strings, integers and `None`.

Seven bulletins rotate one position every twelve seconds. Five revisions
change three visible pages apiece. Across 144 frames there are **22 distinct
pages** without the clock. The other 122 repeat the page from seven frames
earlier. Each writer caches up to 16 encoded pages and 64 individual JSON
tokens by value. Token reuse helps as translated text moves between rows.
Every request joins the clock and encoded page into a full reply. Unique
messages still pay for hashing, escaping, cache insertion and copying.

## Checks

| View | Seed | Frames | Changed fields | Output bytes |
| --- | ---: | ---: | ---: | ---: |
| Shuttle | 1 | 180 | 1,253 | 37,018 |
| Shuttle | 2 | 180 | 1,253 | 37,020 |
| Concourse | 1 | 144 | 2,110 | 174,022 |
| Concourse | 2 | 144 | 2,100 | 173,611 |

Changes compare adjacent frames. The check verifies every byte against
sorted `json.dumps` output, including saved replies and interleaved layouts.
Extra cases exercise label escaping, midnight, integer limits, Unicode,
a 2,048-character field, nulls and cache eviction. No timings were taken.
