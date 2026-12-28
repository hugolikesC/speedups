# Correcting a vibration alarm history

A logger records one unsigned sample per byte. Values from 32 through 223
are in band. Twelve consecutive readings outside this range start an alarm,
even when the signal switches between the low and high extremes. The next
in-band sample resets the detector. A longer excursion still counts once.

The synthetic log has 80 packets of 640 samples plus two partial end packets.
Corrections arrive out of order. They restore dropped samples, remove
duplicates, adjust boundary readings and replace packet fragments. Reversing
sensor polarity changes the readings while preserving their classification.
Every byte counts, including raw zero and samples in an incomplete packet.

```python
from workload import cases, special

initial, transitions, costs, edits = cases(1)["sustained-alarm"]
monitor = special(b"\x00" * 12 + b"\xff" * 12, transitions, costs)
assert monitor.value() == (12, 1)
assert monitor.replace(12, 12, b"\x20") == (12, 2)
assert monitor.replace(12, 13, b"") == (12, 1)
assert monitor.replace(0, 24, b"") == (0, 0)

monitor = special(initial, transitions, costs)
for edit in edits:
    monitor.replace(*edit)
assert monitor.value() == (12, 112)
```

## Detector

The answer is `(state, score)`. State is the trailing out-of-band run length
capped at 12. Score is the number of alarm episodes in the entire current
log. All in-band columns of the table reset the state to zero. An outlier
advances state `s` to `min(s + 1, 12)` and adds one to the score only when
`s == 11`. The empty log gives `(0, 0)`.

## Local update

The specialist uses these fixed rules directly. It stores a bytearray of flags,
one for an outlier and zero for an in-band sample. A synthetic zero flag at
the front lets the detector recognise an episode starting at the very first
sample. Each alarm corresponds to one occurrence of a zero flag followed
by twelve ones. The pattern has no internal zero, so matches cannot overlap
and `bytearray.count` finds every episode.

For a replacement of `[start, stop)` with `m` bytes, let `a = start + 1`
and `b = stop + 1` account for the leading flag. A match starting before
`a - 12` ends before the edit. A match starting at or after `b` moves
intact with the suffix. This leaves just two search ranges, clipped to the
buffer ends.

- Subtract the old matches in `[a - 12, b + 12)`.
- Splice the flags and add the new matches in `[a - 12, a + m + 12)`.

Both ranges matter even when inserting or deleting. A match can cross an
empty gap. Equal flag sequences need no work after comparison. If fewer
than twelve unchanged samples follow the edit, the last twelve flags
determine the new state. Otherwise the previous state still applies.

## Checking the work

Run `python3 -B check.py` with Python 3.10 or later. It checks all table
entries, compares every revision to a full table walk, checks the score
with a separate regular expression and exercises 16,200 edits and their
inverses around short runs. It also interleaves two logs of arbitrary bytes.

| Seed | Bytes across 88 versions | Score changes | Count range bound | Suffix bytes on resizes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 4,508,798 | 63 | 58,121 | 1,112,629 |
| 2 | 4,507,645 | 67 | 58,321 | 1,400,548 |

The count bound sums the initial flag length and at most `d + m + 48`
flag positions per edit removing `d` samples. It excludes translation,
comparison, tail checks and data movement. The last column sums unchanged
suffix lengths on size changes. Actual copying depends on buffer allocation.

Setup and retained storage are linear in log length. Reading the answer
costs constant time. Equal-length edits take work proportional to the patch
length plus a fixed allowance for the boundaries. A resize can shift the
suffix or reallocate the whole buffer, giving worst-case linear work in
the old length plus the insertion length.
