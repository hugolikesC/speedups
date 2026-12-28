# Keep a finite-state scan current

A line counter needs one bit of memory to treat CRLF as one break while
also accepting bare CR and LF. Removing the byte between CR and LF can
change the count even though both line-ending bytes survive.

~~~python
from speedups.accelerator import Accelerator

# State 1 means the preceding byte was CR.
row = bytes(b == 13 for b in range(256))
table = (row, row)
weights = tuple(
    tuple(int(b == 13 or (b == 10 and not previous_cr)) for b in range(256))
    for previous_cr in (0, 1)
)
scan = Accelerator().scan(table, weights, start=0)
assert scan.apply(b"a\rb\n") == (0, 2)
assert scan.edit(2, 3, b"") == (0, 1)
assert scan.apply(b"a\r\nb\r") == (1, 2)
assert scan.stats.length == 5
scan.clear()
~~~

## Inputs and answers

Supply a plain tuple of 1 to 256 plain bytes rows. Each row has 256 entries.
For state `s` and byte `b`, add `weights[s][b]` to the running score, then move
to `table[s][b]`. Every destination and the starting state must be in range.
The optional weights have the same shape as the transition table, in a
plain tuple of plain tuples of Python integers. Signed values and sums
can exceed machine integer limits. Omitting weights gives a score of zero.

Every call answers for the entire current document from the fixed starting
state and zero score. The result is an immutable pair of terminal state and
total score. Empty input returns `(start, 0)`. Use a single caller at a time.

* `apply(document)` accepts a complete plain bytes snapshot.
* `edit(begin, end, replacement)` replaces the half-open byte range
  `[begin, end)` with plain bytes, using offsets in the latest successful
  version. An insertion has equal offsets. A deletion uses empty bytes.
* `clear()` forgets the document, cached transitions and adaptive history.
  Counters remain cumulative. An edit before the first snapshot or after
  clearing raises `RuntimeError`.
* Wrong types, including booleans as integers, raise `TypeError`. Invalid
  shapes, states and offsets raise `ValueError`. Invalid calls preserve the
  previous document, answer and statistics.
* Verification reconstructs the edited bytes and checks the result against
  a full walk before publishing each answer. It adds linear work. Use
  `Accelerator(verify=True)` while checking an integration.

## What gets reused

The engine can represent a document as two balanced byte trees around a
small edit window. Each node remembers up to eight observed starting states.
For each it stores the exit state and score through that exact substring.
To join two pieces, pass the left exit state into the right piece and add
the two scores. Deterministic transitions and additive scores make this
rule exact even when the scores are negative. Processing order matters.

A splice keeps unchanged subtrees. It can skip an entire suffix once the
new path enters a retained subtree in a remembered state. A never-seen state
may force a walk to the end. An append only needs to scan the additional
bytes when the index is active. For a single state a small edit can subtract
the removed score and add the new one.

Complete snapshots use the package's exact common prefix and suffix search
to discover one replacement. Separated changes can leave a large unchanged
middle inside that replacement. Alternating between edits and snapshots can
require materializing the previous version. Supplying byte offsets directly
avoids this discovery step.

Choose `Accelerator(strategy="direct")` for a literal walk after every
call, including repeats. Choose `Accelerator(strategy="reuse")` to keep the
index active for every document. The default is `strategy="auto"`.

The automatic policy starts indexing at 2,048 bytes with weights and 4,096
without. It usually scans directly if less than half the new document
survives from the old version. Appending can still use the old answer. Four
consecutive patches walking at least three quarters of their respective
documents trigger three direct scans on subsequent changes. Identical
documents skip the scan. These choices depend on observed work and size,
so a particular machine or workload may favor a fixed strategy.

## Costs and counters

`scan.stats` returns an immutable record. `calls` counts successful snapshots
and edits together. `edits` counts just the latter. `unchanged` counts no-op
shortcuts, `full_scans` counts direct walks and index builds, and `patches`
counts updates to an existing index. These three categories sum to calls.
`length` and `indexed` describe the current version.

`direct_bytes` sums the lengths of all requested documents, including
repeats. `scanned_bytes` counts actual byte transitions in the algorithm,
including any removed bytes walked for subtraction. `cache_hits` counts
subtree lookups served from memory and append or single-state shortcuts.
`verified_bytes` counts the additional full walks for verification.

The local-edit test starts with 65,536 bytes and changes one byte 60 times.
Either input form uses 67,642 transitions in automatic mode, compared with
3,997,696 for literal complete scans. The adversarial test changes the entry
state of every suffix and reaches full scan work. These counts omit byte
comparison, copying, tree maintenance, allocation and interpreter overhead.
They cannot predict elapsed speed on their own.

Leaves span 128 to 1,024 bytes. The edit window holds at most 255 bytes.
Splitting and joining use logarithmic tree depth. The engine stores the
current bytes, any complete snapshot retained for comparison, and bounded
rows per node. Very large scores also increase the cost of integer storage
and addition. Tiny inputs, widespread rewrites, frequent state changes and
simple built-ins such as `bytes.count` can favor direct processing.
