# Stocktake editor

A live counter tracks field and line separators while someone edits a
stocktake sheet. Each of 16 sessions corrects a quantity, opens or reopens
a note, appends a qualifier and closes the note. The cursor then jumps
across the sheet to cut one to three records and paste them beside the
correction. Each of the 96 edits gets a full answer, including the moments
when an unmatched quote changes the meaning of the rest of the file.

Run `python3 -B -bb check.py` with Python 3.10 or later. It replays seeds
1 and 2 against whole rescans and an independent byte loop. It also checks
all three-piece splits and short replacements on words of up to four
symbols, then exercises arbitrary bytes, interleaved edits and saved replies.

## Exact byte rules

Start outside quotes. Every double quote (34) toggles the mode. Count
commas (44) and line feeds (10) separately in each mode. All other bytes,
including CR, backslash and NUL, have no effect. A doubled quote toggles
twice even when split across pieces. Unclosed quotes leave the final mode
open. This counts separators without validating CSV or adding a line feed
for an unterminated last record.

`scan(data)` returns `(p, c0, l0, c1, l1)`. Here `p` is quote parity.
The first count pair covers separators outside quotes, the second those
inside. Equivalently, pair `v[s]` counts outside separators if the piece
starts in mode `s`, where 0 means outside and 1 means inside.

For consecutive pieces `A` and `B`, `merge` uses

```text
p(AB)    = p(A) XOR p(B)
v(AB)[s] = v(A)[s] + v(B)[s XOR p(A)]
```

Both ways of grouping three pieces enter the third in mode
`s XOR p(A) XOR p(B)` and add the same pairs. This proves associativity.
The empty input gives five zeros. Order matters because a quote immediately
before a comma moves that comma into the second pair.

For example, insert one quote at byte offset zero. The half-open range
`[0, 0)` removes nothing, but the whole file changes mode.

```python
from workload import merge, scan, special

sheet = special(b"a,b\n", scan, merge)
assert sheet.value() == (0, 1, 1, 0, 0)
assert sheet.replace(0, 0, b'"') == (1, 0, 0, 1, 1)
```

## Direct index

`special(initial, scan, merge)` stores the positions of the three marker
bytes as bits of an integer. Counting set bits before an edit gives the
edit's index in the marker sequence. Three more integers, indexed by
marker number, track commas, line feeds and quote parity through each
marker. Ordinary text can move later positions without changing this sequence.

Within the pasted marker sequence, all positions left after marking commas
and line feeds are quotes. XOR with shifted copies at distances 1, 2, 4
and so on doubles the span covered until each bit holds prefix parity. An odd
entry mode complements these bits. If the old and new exit modes differ,
the index complements the entire surviving suffix's parity bits in one
masked operation. Intersections with comma and line-feed bits give
the inside counts. Subtracting from the totals gives the outside counts.

The reference scan takes linear time and temporary space. Merging requires
only a few integer operations. For `n` bytes and `m` markers, the direct
index uses at most `n + 3m` payload bits plus integer and object overhead
and the cached answer. It retains no text or edit history. `value()` takes
constant time. A splice reads the inserted bytes and can touch a linear
number of integer limbs across the document.
Building parity for `k` pasted markers takes logarithmically many passes
over their bits. The index is specific to these byte rules, and a full
rescan can be simpler for small files or wholesale replacements.
