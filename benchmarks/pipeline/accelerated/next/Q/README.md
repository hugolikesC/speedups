# Clock walls and weekday widgets

Both feeds use synthetic clocks with fixed UTC offsets. They cross Sunday
midnight at UTC and include half-hour and quarter-hour offsets. They never
read a system clock or a time zone database. There are no daylight saving
transitions or leap seconds.

`stream.cases(seed)` returns two triples of names, frames and a writer
factory. Call `factory(names)` once, then `writer.encode(values)` for each
complete tuple. Every reply is an immutable ASCII JSON array of sorted
label and value pairs with one trailing line feed.

| Feed | Labels | Frames | Bytes per reply | Total bytes |
| --- | ---: | ---: | ---: | ---: |
| `world-clocks` | 40 | 150 | 962 | 144,300 |
| `weekday-digits` | 120 | 160 | 2,042 | 326,720 |

## Updating a clock face

The wall displays 40 offsets once a second. Every face changes on every
update. `FaceWriter` accepts independent eight-character ASCII times in
24-hour `HH:MM:SS` format. It needs no assumption that clocks agree on
the second or advance by a particular interval.

With labels such as `UTC+0545`, each value occupies eight bytes and the
next starts 24 bytes later. The writer sets up a JSON bytearray once.
It joins the incoming times into a packed ASCII string and copies the
eight-byte cells to every third eight-byte position in one strided
`memoryview` assignment. Both views use the same native `Q` format. No
integer interpretation or byte-order conversion is needed.

## Updating digit widgets

A sign polls 24 clocks every 15 seconds. Five digit addresses per clock,
`/0` through `/4`, hold the ISO weekday (Monday is 1) and the four digits
of the local hour and minute. There are 39 minute changes and 120 equal
adjacent replies. `DigitWriter` accepts plain integers from 0 through 9.
It translates packed digits to ASCII and writes them 17 bytes apart in
one extended slice. An equal input tuple can reuse the previous reply.

## Limits and verification

Labels are distinct Unicode strings. Both writers sort raw labels before
JSON escaping and prepare a permutation for unsorted inputs. They rely on
the value schemas above. They copy the mutable layout to immutable bytes
before returning. Storage is bounded by one layout and its current data.

The stride depends on the escaped label width. Unequal widths use a format
string with literal percent signs protected. Faces also use that fallback
if the stride is not a multiple of eight or the native copy unit is not
eight bytes.

Run `python3 -B -bb check.py` with standard-library Python 3.10 or later.
The checks regenerate seeds 1 and 2, compare every reply with a fresh
sorted JSON dump, retain earlier replies and check local time arithmetic
with `datetime`. Extra fixtures cover asynchronous clocks, jumps, label
permutations, control characters, surrogate pairs and both layout paths.
The byte counts describe output size only.
