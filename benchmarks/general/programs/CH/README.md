# Readiness after independent edits

A document, audio buffer or shift schedule is ready only when every part
passes its own check. One known failure settles the answer until that part
changes. While it persists, a later replacement of another part can make an
earlier replacement irrelevant.

## Contract

`direct`, `strong` and `optimized` each accept `(kind, initial, edits)`.
The initial tuple contains immutable parts. Each edit is a tuple
`(zero_based_index, replacement)` replacing one entire part at a valid
index. The result is a tuple of booleans for the initial state and then
every edit, in order. An empty collection is ready.

| Kind | Part | Readiness criterion |
| --- | --- | --- |
| `pages` | ASCII text | All characters are printable. |
| `audio` | Nonempty tuple of integer samples | Each sample fits signed 16-bit audio. |
| `roster` | Tuple of integer staff identifiers for simultaneous assignments | Each identifier occurs at most once within that shift. |

```python
from trial import optimized

job = ("pages", ("a", "b"), ((0, "\t"), (1, "\n"), (1, "c"), (0, "d")))
assert optimized(job) == (True, False, False, False, True)
```

Here the tab keeps the document invalid while the second page changes
twice. Only its final text needs checking when the first page is fixed.

## Methods and costs

- **Direct** updates a list and short-circuits a fresh scan at the first failure.
- **Strong** tracks every failed index in a set. After initialization it
  tests only the replacement, with one set update.
- **Optimized** remembers one failed index and keeps a dictionary of
  unchecked parts by index. Every other part is known to pass. An edit
  away from the failure only writes its latest value into the dictionary.
  Fixing the failure drains pending values until the next failure or until
  all pass. When ready, only the replacement needs testing.

For N parts and E edits, direct uses at most N(E + 1) tests. Strong uses
exactly N + E. Optimized tests each version at most once, either on arrival
or on removal from the dictionary. Superseded pending versions and those
still pending at the end incur no test. Initialization, updates and removals
take O(N + E) expected bookkeeping work and O(N) state for the incremental
methods. One repair can trigger up to N tests. All methods also store
O(E + 1) answers. Text and audio checks are linear in part length in the
worst case. Roster checks use a temporary set and expected linear work.

The shortcut requires pure independent checks and a single readiness bit.
Cross-part rules, reporting every error, or a strict per-edit latency limit
can favor another design. The adverse input changes each short page once
while another is invalid, then repairs it. Every version needs checking and
deferral adds dictionary work.

## Replay

Run `python3 -B check.py` here with Python 3.10+. The script compares both
seeds against independent rules, checks saved answers and exhausts short
edit sequences with version tracking. It prints seed, case, answer count,
ready count and actual tests for direct, strong and optimized in that order.
