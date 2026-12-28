# Forward gain on a tick tape

Each byte is one unsigned price level in a synthetic feed. For any tape,
`scan` returns `(length, low, high, gain)`. Gain is the largest rise from an
earlier tick to a later one, or zero if none rises. In the example below,
the gain starts at two because the only rise is from four to six.

```python
from workload import merge, scan, special

tape = special(bytes([9, 4, 6, 1]), scan, merge)
assert tape.value() == (4, 1, 9, 2)
assert tape.replace(2, 2, bytes([8])) == (5, 1, 9, 4)
```

## Combining summaries

The empty tape gives `(0, None, None, 0)` and merging it on either side
returns the other summary. For two nonempty tapes, add the lengths and
take the smaller low and the larger high. The best pair is
inside the left tape, inside the right tape, or crosses the join. The
crossing gain is `right.high - left.low` because every left tick precedes
every right tick. Taking the maximum of these three candidates gives the
summary of concatenation, proving associativity. Order matters.

## Finding a rise

Below 2,048 bytes the scanner tracks the running low and the target
`low + best_gain`. Only a tick above this target improves the gain. The
target never exceeds the high, so the same test catches each new high.

For larger tapes the scanner probes the 256 possible prices with `find`
and `rfind`. If the first low precedes the last high, their difference is
optimal. Otherwise it considers sale prices from highest to lowest,
keeping only those whose last position extends farther right. It visits
entry prices from lowest to highest, keeping only those whose first
position extends farther left. Every discarded choice has a better or
equal alternative in the required direction. Each time an earlier entry
makes a higher sale available, lower sales can be discarded permanently.
Allowing an equal position contributes only zero. For spread `D = high - low`,
locating the extrema costs `257 - D` searches. The sale and entry sweeps
need at most `D + 1` and `D` more. That is at most 513 searches in total,
some of which can traverse most of the tape.

## Editing

The specialist owns a bytearray and records the entry price of one
winning pair. Each splice replaces the half-open interval `[start, stop)`.
The search for new extrema starts from the old range widened by the
inserted ticks. An ordered low and high
settle the answer immediately. Otherwise let `P`, `X` and `S` denote the
surviving prefix, inserted bytes and surviving suffix. An upper bound is
the greatest available candidate below.

- The old gain bounds every pair of surviving ticks.
- A pair inside `X` contributes at most `gain(X)`.
- The two crossing candidates are `high(X) - low(P)` and
  `high(S) - low(X)`. Searches skip prices that cannot raise the bound.

Empty pieces contribute no pairs. Any improvement uses a new tick, and a
pure insertion preserves the old pair. If a deletion puts the old winning
pair in doubt, the specialist checks whether its entry price
still occurs before its sale price. If so the bound is attained. If not,
the price sweep recovers the exact gain. Identical replacements return
immediately. Whole replacements and tapes shorter than 256 bytes otherwise
use a fresh scan.

Reading a saved answer and merging cost constant time. The engine retains
one bytearray, one summary and one entry price. A sweep uses at most 256
temporary sale records. With a fixed byte alphabet, setup and edits take
linear time in the worst case. Searches can revisit the same bytes and
resizing can move the suffix.

## Reproduce

`cases(seed)["tick-tape"]` starts with 16,384 ticks from a bounded random
walk. Each of 16 batches includes a retransmission. The stream removes
that duplicate, fills a late packet, revises a stretch around an extreme
and expires the oldest ticks. Across the 81 states per stream, the gain
falls short of the full price range 42 times for seed 1 and 26 times for
seed 2.

Run `python3 -B check.py` with Python 3.10 or later. It compares every
updated answer to an independent reverse scan. It also checks split laws,
arbitrary bytes, retained answers and repeated reads across independent
instances.
