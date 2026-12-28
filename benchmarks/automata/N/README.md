# Unresolved template slots

A report editor marks unfilled columns with the literal directive `||slot||`. In a row like `||item||slot||slot||price||`, the two placeholders share their middle delimiter. The editor reports how many bytes at the end can begin the next directive and how many complete directives it found, in that order.

The scanner is case-sensitive and counts every occurrence, even in malformed rows or arbitrary binary input. A row with three pipes between adjacent slots still has two matches. There are no quoting, escaping or decoding rules.

```python
from workload import cases, special

_, transitions, costs, _ = cases(1)["template-slots"]
editor = special(b"||slot||slot||", transitions, costs)
assert editor.value() == (2, 2)
assert editor.replace(2, 6, b"rate") == (2, 1)
assert editor.replace(13, 14, b"") == (7, 0)
```

## Scanner

The eight states encode the longest proper prefix of the directive that is also a suffix of the bytes scanned. Each transition row inherits its mismatch entries from the longest shorter matching prefix, as in Knuth–Morris–Pratt matching. Completing a directive adds one to the score and leaves state 2 because its final two pipes can open the next directive. All other costs are zero. An empty document yields `(0, 0)`.

## Local updates

The specialist stores a bytearray and the latest answer. For a splice replacing `[i, j)`, it subtracts hits wholly inside the removed interval plus up to seven bytes on each side. It applies the splice, then adds hits in the corresponding new window. Neither flank alone can contain the eight-byte token. These windows therefore cover exactly the potentially changed hits, including those spanning an insertion point or a deletion seam. If most bytes were removed, the editor scans the resulting buffer. Seven untouched trailing bytes suffice to preserve the state.

Each counting chunk owns up to 65,536 possible start positions and reads seven extra bytes when available. The first hit is found directly. The next can start as early as six bytes later. From that second hit onward, a temporary copy replaces `||slot` with `||||slot` before using the built-in disjoint count. Every replacement extends a pipe run that already contains at least two pipes. It preserves which `slot` words have qualifying runs on both sides and gives neighbours enough pipes to match separately. The six-byte opener cannot overlap itself, so this temporary expansion adds at most one third to the copied length.

Initial scanning costs `O(n)`. For old length `n`, removed length `r` and inserted length `a`, counting costs `O(1 + a + min(r, n-r))`. Resizing may move the suffix or reallocate the buffer, making the whole edit `O(n + a)` in the worst case. Reports take constant time to read. Storage scales with the current document plus bounded scanning scratch. The specialist assumes this exact directive and table.

## Histories and checks

Each synthetic history starts with 896 report lines and an unfinished footer. Eight rounds paste new sections, cut stale lines, edit overlapping placeholders and finish then shorten the footer. Raw edits can split field names. The new markers cross successive 8 KiB boundaries at all seven interior splits.

| Seed | Initial `bytes.count` | Initial overlapping count | Bytes across 65 states | Initial bytes plus old and new search windows |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1,536 | 1,823 | 5,886,975 | 328,764 |
| 2 | 1,516 | 1,768 | 5,896,051 | 338,399 |

The last two columns show logical input lengths. They exclude repeated passes, temporary expansion, suffix checks and buffer movement.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The check compares a byte-by-byte table walk, a regular expression allowing overlaps and the specialist. It covers all 2,048 transitions, generated edits, arbitrary binary edits, interleaved instances, dense overlaps, truncated endings and chunk boundaries.
