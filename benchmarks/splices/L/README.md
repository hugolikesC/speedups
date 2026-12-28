# Checksums for line-scan repairs

A line scanner captures a gray calibration chart as an uncompressed strip,
one byte per pixel and 512 pixels per row. The editor displays the current
file length and Adler-32 checksum after every repair. A checksum helps detect
accidental changes. Different images can have identical answers.

`cases(seed)` generates five synthetic acquisitions. For each one, the editor
pastes missing bands of 16–40 rows, deletes repeated rows, replaces a damaged
band with a different number of lines and touches up small groups of pixels.
The generator records the inverse of each simulated defect so the 15 repairs
restore the original 384 rows. Four whole-file replacements bring the total
to 79 edits. Each state has 264–436 rows. The checksum algorithms accept
arbitrary bytes and offsets, including cuts inside a row.

```python
from workload import cases, special

initial, scan, merge, edits = cases(1)["strip-scan-repair"]
editor = special(initial, scan, merge)
before = editor.value()
after = editor.replace(*edits[0])
```

## Combining two scans

The baseline returns `(len(data), zlib.adler32(data))`. Write the low and high
16-bit halves as A and B. Starting at (1, 0), Adler adds each byte to A and
then adds A to B. Reduce these sums modulo 65,521 and keep lengths exact.

Appending Y after X adds the same offset A(X) − 1 to every running sum in Y.
This gives the ordered merge rule below.

```text
n(XY) = n(X) + n(Y)
A(XY) = A(X) + A(Y) − 1
B(XY) = B(X) + B(Y) + n(Y) × (A(X) − 1)
```

The empty summary is `(0, 1)`. Both groupings of any three chunks reproduce
the same complete scan, so merge is associative.

## Updating the checksum

The specialist keeps a bytearray, the answer and one saved prefix sum.
Suppose an edit replaces D in LDR with I. Let S and T be the two halves of
Adler initialized at zero, as returned by `zlib.adler32(chunk, 0)`. For the
same chunk the usual initial value gives A = 1 + S and B = n + T. Subtracting
the merge formulas for LIR and LDR gives

```text
delta = n(I) − n(D)
diff  = S(I) − S(D)
A'    = A + diff
B'    = B + T(I) − T(D) + delta × A(L) + n(R) × diff
```

When delta is a multiple of 65,521 the prefix term vanishes. Otherwise the
editor recovers A(L) from the nearest known point to the cut, using the
start, the end or its saved prefix. A saved point inside D splits its scan
in two. The first part supplies the sum to subtract and seeds the second
part. No byte of D needs to be scanned twice. The editor then saves A at
the end of the paste. Edits that skip prefix recovery adjust the saved
point if it follows D or discard it if D crosses it.

Let g be the gap from the nearest known point to D, or zero when the prefix
term vanishes. Including the option of a full rescan, the checksum reads
`n(I) + min(n(D) + g, n(L) + n(R))` bytes. Setup copies and scans the file
once. `value()` is constant time. Length changes can still move a long suffix
in memory, and a full replacement needs a full scan. The editor retains the
current buffer and a constant number of integers.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks cover both
streams, arbitrary splits and bytes, wraparound, equal-checksum edits, saved
answers and interleaved editors.
