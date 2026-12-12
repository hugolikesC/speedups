# Vector illustration inspector

`stream.cases(seed)` returns two synthetic reports. Each contains `(names, frames, writer_factory)`. Construct `writer_factory(names)` once and call its `encode(values)` method on each complete tuple. Each reply is a compact JSON array of `[label,value]` pairs, sorted by the original labels and encoded as ASCII with one final line feed.

## Rotating a path

`path-rotation` follows a closed cubic Bézier outline during a quarter turn. Each of 24 knots has three points, the anchor and two opposite handles. The panel receives 144 x and y display strings, such as `-12.375 pt`, in each of 151 snapshots. Integer arithmetic rotates the original points and rounds to the nearest thousandth of a point. The display formatting happens upstream of every writer.

These text boxes contain an optional ASCII minus sign, decimal digits, a period, three more digits and the suffix ` pt`. They cannot contain characters that need JSON escaping. The constructor quotes the labels once and puts the punctuation and quotation marks in the even slots of a list. One extended slice assignment fills every odd slot from the tuple. A join and ASCII encoding finish the report. This does the same work even if just one coordinate changes.

## Editing layer switches

`layer-switches` shows blur, fill, glow, hide and lock for 48 paths over 120 snapshots. Each switch is the integer 0 or 1. Blur, fill and glow edits skip locked artwork. Visibility and lock remain editable. An isolation preview temporarily shows eight paths before restoring the visibility settings.

Each value occupies one output byte. Equal escaped label widths put those bytes at regular intervals. For pairs of width `w`, the first digit sits at offset `w - 1` and the stride is `w + 1` including the comma. The writer translates a byte per switch to the corresponding ASCII digit and fills the entire column by slice assignment. It then copies the buffer to immutable bytes. Unequal widths use individual offsets. An unchanged tuple can reuse the last reply.

Both constructors sort labels before quoting and prepare a permutation only when needed. The writers trust their specific value schemas. Free-form text requires ordinary JSON escaping. Each writer keeps only a fixed layout and current state. Even a single changed switch requires copying the complete reply.

## Checks

Run `python3 -B check.py` with Python 3.10 or later. Tests compare every byte with standard JSON in independent forward and reverse runs. They also check rotation and rounding, isolation and restoration, held outputs, permuted labels, Unicode escape collisions and maximum-length text.

| Stream | Seed | Changed fields across adjacent frames | Repeated snapshots | Total bytes |
| --- | ---: | ---: | ---: | ---: |
| Rotation | 1 | 21,593 / 21,600 | 0 | 828,223 |
| Rotation | 2 | 21,593 / 21,600 | 0 | 828,223 |
| Switches | 1 | 610 / 28,560 | 36 | 547,440 |
| Switches | 2 | 508 / 28,560 | 20 | 547,440 |

The seeds generate different outlines despite matching totals. The table describes the inputs and output volume only.
