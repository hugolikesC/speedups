# Refrigeration line telemetry

A refrigeration line sends complete JSON snapshots. Its two protocols have
a useful constraint in common. Exactly one byte can vary in each field.

## Fan pulses

`fan-pulses` models 96 fan tachometers in twelve sections. Each reading is
a plain integer from 0 through 9. With two pulses per revolution, a 100 ms
window spans `rpm / 300` pulses. The simulator carries each fan's fractional
phase into the next window, so neighboring counts can differ even when the
speed is steady. Section speeds vary once a second, with small offsets and
jitter per fan. The maximum modeled speed is 2,696 rpm. Even with a carried
fraction the count cannot reach ten.

## Zone modes

`zone-modes` models 144 zone controllers on twelve racks reporting twice a
second. Each value is a one-character string. The codes are `C` for cooling,
`I` for idle, `D` for defrost, `R` for drainage and `F` for fan delay. Each
controller runs 48 cooling and idle cycles, then defrosts, drains and waits
for its fans. Starting phases and durations vary independently. Long dwell
times produce repeated complete snapshots.

## Writers

```python
from stream import cases

names, frames, writer_factory = cases(1)["fan-pulses"]
writer = writer_factory(names)
for values in frames:
    packet = writer.encode(values)
```

Each writer receives a tuple in label order. It returns immutable ASCII bytes
for a compact JSON array of label and value pairs sorted by label, followed
by a line feed. Labels are distinct strings of up to 2,048 code points.

Construction sorts the original labels before escaping them and builds a
private byte array with the full JSON punctuation. For sorted labels with
equal escaped width `w` including quotes, adjacent pulse digits are `w + 5`
bytes apart. Mode letters are `w + 7` bytes apart because of the value quotes.
Both generated layouts have a stride of 24 bytes. Other label orders or
widths use individually recorded offsets.

The pulse writer translates the integer tuple into ASCII digits with a
256-byte table. The mode writer joins the letters and encodes them as ASCII.
One extended slice assignment places all readings into a regular layout.
Converting the byte array to `bytes` protects previous replies. The mode
writer reuses its last reply on an equal snapshot.

The caller guarantees the indicated value domains and one reading per label.
The writers skip validation. Negative or multi-digit counts, missing readings
and longer mode names would need a different layout. Even a single changed
reading requires a complete packet copy.

## Check

Run `python3 -B check.py` with Python 3.10 or later. The check compares all
replies to compact `json.dumps` output, interleaves independently ordered
writers, retains old replies and covers all allowed readings. Label tests
include controls, surrogate pairs, irregular widths and equal JSON escapes.
The four-label test exhausts 10,000 counter tuples and 625 mode tuples.

| Protocol | Seed | Fields × snapshots | Changed readings between snapshots | Repeated snapshots |
| --- | ---: | ---: | ---: | ---: |
| Fan pulses | 1 | 96 × 192 | 10,040 / 18,336 | 0 |
| Fan pulses | 2 | 96 × 192 | 8,728 / 18,336 | 0 |
| Zone modes | 1 | 144 × 180 | 126 / 25,776 | 92 |
| Zone modes | 2 | 144 × 180 | 113 / 25,776 | 89 |

These are counts from synthetic data. They do not measure runtime.
