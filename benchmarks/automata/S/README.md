# Parcel hold log

A sorting depot needs the number of completed priority records on hold,
excluding test scans. The synthetic `parcel-hold-log` case starts with
1,024 records. Each of 12 cycles appends a batch in two pieces, corrects a
recent record and an older tag, adds an override, rolls back a run of
records, replays it with a fixed mode tag and retires the oldest records.
All 96 edits return an answer. Some change a tag that a later tag overrides.

## Byte rules

A field setting is the byte `@` immediately followed by an uppercase code.
The last setting of each field on the line wins.

| State bit | Set | Clear | Default |
| --- | --- | --- | --- |
| 1 | `@P` priority | `@S` standard | Standard |
| 2 | `@H` held | `@R` released | Released |
| 4 | `@T` test | `@L` live | Live |

Bit 8 means the last byte was `@`. Another `@` arms the next byte again.
Every other byte clears that pending bit. Unrecognized codes, CR, NUL and
non-ASCII bytes leave the three fields unchanged. LF (10) adds one exactly
when the low three bits equal 3, then resets all four bits. Only LF scores.
An incomplete last line retains its state, including a trailing `@`.

`value()` and `replace(start, stop, data)` return the whole document's
`(state, score)`. Offsets select a half-open byte range. The following
edit changes a test scan into a live hold.

```python
from workload import cases, special

_, transitions, costs, _ = cases(1)["parcel-hold-log"]
log = special(b"@P@H@", transitions, costs)
assert log.value() == (11, 0)
assert log.replace(5, 5, b"T\n") == (0, 0)
assert log.replace(5, 6, b"L") == (0, 1)
```

## Direct evaluator

The specialist keeps a bytearray and the current answer. Appends resume
from the saved state. Within one line, reverse searches identify the last
setting of each field. Editing an unfinished line changes only the state.

For a multiline splice, restart just after the preceding surviving LF.
If both versions end the splice on a record boundary, the suffix starts
in state zero. Otherwise include its first surviving LF, or scan to EOF.
Subtract the old window's score and add the new one. A reset leaves the
suffix state unchanged. Without a reset, use the new window's final state.
If the old window covers at least half the document, scanning the whole
new document reads at most as many bytes as scanning both windows.

### Three carries scan a block

For up to 4,096 bytes, map LF, `@`, P, S, H, R, T and L to bits 7 through
0 respectively. Pack the bytes little-endian. Shifting the `@` bit by nine
places marks the next byte's high bit. A pending `@` arms the first byte.

For each field, start with all ones except zeros at the high bits of LF
and recognized clear codes. Add a mask with ones at the high bits of
recognized set codes, plus the incoming flag as carry-in. An ordinary
one propagates the carry. A set code starts or maintains it, while a clear
code stops it. At LF the sum's high bit equals the incoming flag and the
carry stops. Count LF positions with both priority and hold bits set and
the test bit clear. The three overflow bits and a final `@` flag pass to
the next block.

## Checks and cost

Run `python3 -B -bb check.py` on Python 3.10 or later. It checks all
16 states and 256 next bytes, both generated streams and interleaved
binary edits against a table walker, including a tag split across blocks.

Scanning is linear with bounded block scratch space. The log stores the
current bytes and no history. Reading the answer is constant time.
Scoring usually touches only the affected lines. Long lines, large splices
and moving the suffix of a resized bytearray can cost linear time in the
document size. This implementation assumes exactly the rules above.
