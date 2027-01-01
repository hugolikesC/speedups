# Skipping a history when its suffix determines the final state

A bounded counter, a document layout mode and a display controller can
all consume events through a fixed table of state transitions. Sometimes
a few recent events erase every distinction between earlier states. The
kernel looks for proof of that fact before reading the rest of a history.
It needs only the table and the histories. It assumes no particular state
numbering or order property for correctness.

For example, consider states 0 through 4 and an event whose row is
`[1, 2, 3, 4, 4]`. No single application resets the counter. If the last
four events of a 64-event history use this row, both extreme states end
at 4. The row is nondecreasing, so all intermediate states also end at 4.
The kernel evaluates eight endpoint transitions and inspects the row,
leaving the first 60 event bytes unread for this history.

## Deciding whether a suffix is enough

For a history of length n, try suffix lengths 4, 16, 64 and so on through
n/16. Start each trial at states 0 and S − 1. Distinct results rule out
a constant suffix map. Equal results give a proposed final value. For two
states the test already covers every possible input. Otherwise, classify
rows on demand, retaining their classifications only during this call.

* A constant row anywhere in the suffix merges all trajectories. Later
  events preserve equality.
* If each row is nondecreasing or nonincreasing, their composition is
  monotone in one direction or the other. Its two endpoint values bound
  all intermediate results even when individual events reverse order.
* For arbitrary rows, equality at the endpoints alone is unsafe. The row
  `[0, 1, 0]` leaves state 1 distinct forever. Subject to a work budget,
  propagate the exact set of possible states through the suffix in
  four-event blocks. If that set becomes a singleton, the proposed final
  value is correct. Failure or budget exhaustion leaves the history
  eligible for a longer trial or full evaluation.

The set initially contains every state. Applying a block to each member
and removing duplicate destinations produces exactly its image. The
destination marks use a fresh block number, at most 1024, for each step
within a trial. Compaction writes at or behind the entry just read. By
induction no trajectory is lost. A singleton need not process the rest
of the suffix because the endpoint trial already supplies the final value.

## Accounting for coalescence

Let r(j) be the number of distinct states after j blocks of a particular
trial, with r(0) = S. The exact check through k complete blocks evaluates
4 times the sum of r(0) through r(k − 1) transitions. Each term is at most
the previous one. This bound charges only the states still distinct at
each block boundary. For example, the tested row
`[0, 2, 0, 1, 3, 4, 5, 6, 7, 8, 9]` has successive image sizes
11, 7, 3 and 1. On 512 copies of that event the endpoint probes use
40 transitions across lengths 4 and 16. Verification uses 84 more
through three blocks. Row classification, mark initialization, set
updates and loop control are additional work.

The geometric sum of trial lengths is at most n/12. This bounds endpoint
transitions by n/6. All exact checks together spend at most floor(n/16)
four-event evaluations per history, or n/4 transitions. Initializing
the set and marks is charged to the first S evaluations on each attempt.
Row classification costs O(S) once per encountered event type per batch.

## Replay and storage

Each unresolved history begins replay from its supplied start. For an
alphabet of at most 16 symbols the kernel may build a table of ordered
pairs. Its entry for a followed by b at state x is
`table[b][table[a][x]]`. Construction requires A²S entries and is allowed
only up to 8192 bytes and one entry per eight remaining events. An odd
history consumes its first event separately. This leaves only complete
pairs, with no padding reads. Otherwise replay consumes individual events.

Up to four independent jobs proceed together through their shortest
remaining length. Each keeps its own state, event pointer and output
index. Removing a completed job preserves the sequential order within
every other job. At least one job retires each round, even on ties.
The last one to three jobs finish individually. Empty histories retain
their starts. A one-state machine always returns zero.

For N total events and H histories the worst-case work is O(N + H + AS).
All scratch storage is fixed and local. With eight-byte pointers and
four-byte unsigned integers, the pair data and pointer table take 10,240
bytes, 128 job records take 2,048, row classes take 256, and the live
set and marks take 768. Even counting those arrays together gives 13,312
bytes plus scalar locals and a few job copies. No input is modified.

Permutation histories reject every endpoint trial. Slow convergence,
unhelpful state ordering and large irregular images can also leave the
full replay cost after discovery. A reset just outside the trial limit
can go unseen. Direct serial or interleaved loops can be preferable on
short jobs. The bounds are counts of work and give no elapsed-time result.

## Checks

Compile `kernel.c` and `check.c` as separate C11 translation units and
link them together. The deterministic harness compares every output
byte with a direct loop and guards both ends of the output. It covers all
pairs of transition rows on two and three states with every four-event
binary word and every start, both alone and after a longer prefix. Other
cases cover input aliasing, empty jobs, length and alphabet limits, the
largest total batch, mixed directions, resets, exact image reduction,
false endpoint agreement and both sides of the pair storage limit.
