# Checking interval reuse on an editable display timeline

Run with two trusted Python files in this order.

```sh
python3 -B audit.py path/to/interval.py path/to/candidate.py
```

A display command updates a caption, a source stamp, both fields or
neither. It can also alternate fields by clock phase or ring a chime.
A stamp records the absolute command position and the incoming phase.
The clock then advances or resets. The summary keeps the last write to
each field and the total number of chimes. This ordered operation is
associative because each field retains its latest write and counts add.
The identity is `None`. A merge reuses either input when the typed result
matches it exactly. Other merges create a new object.

The oracle walks the visits backwards to find the two last writes and
counts chimes separately. For repetitions at a fixed index, one clock
period covers all recurring phases. A reset needs only the first visit
and a representative visit at phase zero. This handles counts through
2⁶³ − 1 without using a table of doubled steps. The input records and
contributions reject hashing, equality, ordering and truth tests. The
audit checks exact reply types, distinguishes `False` from `0`, checks
mutators and checks all saved replies again after the stream.

## Cases

* **Ordinary playback** uses 12 phases. It interleaves duration previews,
  edits, resets and queries. A stable caption can accompany a changing
  phase. A fixed phase can accompany a growing chime count. For a command
  that advances six phases, every positive even length agrees, yet an odd
  length still needs its final step.
* **Overlapping windows** warms two neighboring 128-item windows and a
  clipped one. Editing position 79 changes both of the first two windows.
  The write at 95 still hides the edit in a longer query. Removing that
  write must reveal the updated value. Later a caption at 118 combines
  with the stamp at 96, forcing a result different from either operand.
  A separate edit is followed by an unaligned query with no complete
  block, then an aligned query that still needs the pending repair.

| Stream | Queries | Repetitions | Replacements | Clears | Retained replies per evaluator |
|---|---:|---:|---:|---:|---:|
| Ordinary playback | 101 | 594 | 24 | 2 | 695 |
| Overlapping windows | 659 | 8 | 10 | 2 | 667 |

Both evaluators matched the oracle on all 1,400 operations. The first
mismatch raises an error identifying the stream, operation and evaluator.
These cases leave other callback laws and larger index sizes untested.
When the first incompatible write is at 118, a suffix table starting at
zero can consume 119 singleton scans before declining the table and
scanning the requested range directly. The replay makes no timing claim.
