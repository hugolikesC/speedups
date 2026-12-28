# Tab padding in a departure timetable

An editor needs to know how many spaces a fixed-width export will generate from tabs and how far the last line has advanced into the current tab interval. A change to a destination name can affect the following tab even when the edit contains no tab.

`cases(seed)` builds a twelve-day departure board with 1,200 scheduled trains and 90 edits. The edits alternate between dates, retime and reroute trains, restore lost tabs and line endings, revise notes, substitute shuttle departures and finish a footer. Some imported rows run together. The scanner accepts incomplete fields, mixed LF and CRLF endings and an unterminated last line.

## The two outputs

Each scan starts at column zero with a score of zero. The result is `(column modulo 8, spaces emitted by tabs)`. The table has eight rows, one for each possible incoming residue `s`.

| Byte | Next residue | Added spaces |
| --- | ---: | ---: |
| Horizontal tab | 0 | 8 − s |
| Carriage return or line feed | 0 | 0 |
| Any other byte | (s + 1) modulo 8 | 0 |

A tab at a stop emits eight spaces. A literal space advances the column and contributes zero to the score. These rules apply to raw bytes, including NUL and values above 127. A multibyte character consumes one column per byte. This convention suits a byte-oriented export. It does not model Unicode display width or terminal escape sequences.

```python
from workload import cases, special

_, transitions, costs, _ = cases(1)["timetable-tabs"]
board = special(b"1234567\tX\t", transitions, costs)
assert board.value() == (0, 8)
assert board.replace(7, 7, b"8") == (0, 15)
assert board.replace(11, 11, b"A") == (1, 15)
```

The insertion changes the first tab from one space to eight. The second tab still follows one ordinary byte and emits seven spaces.

## Updating after a splice

`special` implements exactly the table above. It keeps a bytearray, the latest immutable pair and the position just after the last tab, CR or LF. These three bytes all reset the residue to zero. If no reset exists the stored position is zero. The length of the trailing run modulo eight gives the final residue.

Within the unchanged suffix, only the **first reset** can have a different cost. Anything after it starts in the same state as before. If the suffix contains a reset, the position of the old last reset shifts by the length change. Otherwise the new last reset is the last one in the insertion, if present, or the last one in the unchanged prefix.

* If both edit fragments contain only ordinary bytes, let `d` be the change in length. If the first reset in the suffix is a tab previously reached at residue `r`, it now costs `8 - ((r + d) % 8)` spaces. Add `r - ((r + d) % 8)` to the score. A line break or the end of the file requires no score correction. A length change divisible by eight leaves every tab cost intact.
* For an edit containing a reset, keep only the last `p` bytes before the cut, where `p` is the incoming residue. They are ordinary bytes and scanning them from zero reconstructs that residue. If the first surviving reset is a tab, append a stand-in for the gap before it, using the gap length modulo eight in spaces followed by one tab. Subtract the score of this context around the removed bytes and add its score around the insertion. Every omitted unchanged byte has the same contribution on both sides.
* If such an edit removes more than half the buffer, scan the new text once. It is shorter than the two edit fragments combined.

For a span starting at residue zero, the score is `len(span.expandtabs(8)) - len(span) + span.count(b"\t")`. Expansion replaces each single tab byte with its spaces. To keep temporary storage bounded, the counter proposes a cut after 16,384 bytes and backs up by the residue at that cut. Those zero to seven trailing bytes are ordinary. Removing them leaves residue zero, so the next block can start independently. The blocks are disjoint and every nonfinal block advances at least 16,377 bytes.

## Costs and checks

Construction takes linear time and lookup takes constant time. For a local edit that removes `a` bytes and inserts `b`, at most `a + b + 30` bytes enter the two expansion calculations. Each side needs up to seven preceding bytes and eight bytes for the following tab. Ordinary edits need no expansion. Searching for resets can still cross a long field, and resizing a flat bytearray can move a long suffix. Worst-case work is linear in the old size plus the insertion length. Persistent storage is one current buffer and constant metadata. A single expansion produces at most `8 * (16_384 + 8)` bytes.

Run `python3 -B check.py` with Python 3.10 or newer. A separate table walker checks all revisions, every incoming residue and gap residue, interleaved binary edits, retained results and block boundaries.

| Seed | Ordinary edits | Changed answers | Total bytes across full documents | Upper bound on expansion input bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 40 | 60 | 3,581,373 | 42,280 |
| 2 | 40 | 62 | 3,637,264 | 43,266 |

Both byte columns include the initial document. The bound covers only input to expansion. It excludes reset searches, expanded output and buffer movement, so it cannot predict elapsed time.
