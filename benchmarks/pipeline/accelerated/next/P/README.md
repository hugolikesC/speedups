# Live build status reports

Run `python3 -B check.py` with Python 3.10 or later. Both synthetic reports
use only the standard library.

```python
from stream import cases

names, frames, writer_factory = cases(1)["localized-tests"]
writer = writer_factory(names)
for values in frames:
    reply = writer.encode(values)
```

Each reply contains all label and status pairs sorted by the original
labels, in compact ASCII JSON followed by one LF.

## Two views

**Runner phases** samples 128 build agents every 30 seconds for an hour.
Each agent cycles through checkout (`C`), build (`B`), test (`T`), upload
(`U`) and pass (`P`). A build or test can instead finish in failure (`F`).
Agents may idle (`I`) between jobs. Observation starts during an existing
job cycle.

**Localized tests** follows eight independent workers parsing 24 fixtures
each. The labels include quoted locales, backslashes and non-ASCII paths.
Each queue advances in order. An active test goes from `WAIT` through
`BUSY` to `PASS` or `FAIL`. One quarantined fixture per locale changes
directly to `SKIP` without consuming a worker interval. Completed results
stay visible.

| Feed and seed | Frames | Changed fields between replies | Exact repeats | Total bytes |
| --- | ---: | ---: | ---: | ---: |
| Runners 1 | 120 | 10,198 / 15,232 | 0 | 399,600 |
| Runners 2 | 120 | 10,107 / 15,232 | 0 | 399,600 |
| Tests 1 | 113 | 376 / 21,504 | 22 | 1,562,338 |
| Tests 2 | 114 | 376 / 21,696 | 18 | 1,576,164 |

Changes exclude the first frame. Byte counts include every response.

## Why fixed widths help

The writer trusts a tuple of uppercase ASCII codes, one letter for runners
or four for tests. Labels are distinct strings. The factory sorts them once
and applies JSON escaping. If each quoted label occupies K bytes and the
code width is W, the first code starts at byte K + 4, counting from zero.
Successive starts are K + W + 6 bytes apart.

A reusable byte array holds the fixed text. One strided assignment replaces
the codes. For four-letter codes, matching memory views copy four bytes at
a time with no numeric conversion. Unequal escaped widths, incompatible
strides or an unsuitable native integer size select a pre-escaped format
string instead. The writer copies changed reports into immutable bytes.
Only the most recent tuple and reply are retained for repeat detection.

This shortcut requires the stated alphabet and widths. Arbitrary messages
need a JSON string encoder. The checker verifies the job schedules and
compares replies with `json.dumps`, including reordered labels, Unicode
edge cases, format punctuation, independent writers and retained outputs.
These are correctness and workload checks. No timings were collected.
