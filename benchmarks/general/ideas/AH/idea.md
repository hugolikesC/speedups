# Reuse a result under a budget for watching reads

A repeated computation can skip every old dependency check on a hit if
writes already rule out stale answers. Charge for discovering the read set
and for checking writes. A burst of unrelated queries, a jump in trace
length or a flood of edits can then consume only a bounded reserve.

## Contract

`Direct(values, run)` and `Reuse(values, run, effort)` each copy a fixed
list of immutable integer cells once. Apply `write(i, value)` and
`ask(key)` sequentially. Keys are plain integers. Indices are canonical integers
in `[0, N)`. Every change must pass through `write`. No concurrent edits,
reentry, hidden input or side effects are allowed. The pure, total
`run(view, key)` observes cells solely by `view[i]`, including all branch
tests and indirect addresses. It returns an immutable answer whose value
matters, with no observable object identity. It cannot retain the view.

After an execution, `effort(key, result)` supplies a cheap nonnegative
integer lower bound on the number of cell reads. The examples recover the exact
count in constant time. An overestimate undermines the cost bound. It
cannot make a stale result valid. Use direct execution if no useful
estimate or complete write mediation is available.

## Mechanism and safety

Only the latest key is eligible. A recording attempt creates a fresh
identity token. Every read of i stamps bucket `i % buckets` in a sparse
dictionary with that token. Only a complete attempt publishes a result.
A live write checks one bucket before assignment. A match discards the
answer even on a same-value write. If the check is unaffordable, discard
without probing. A different query key also discards the answer.

A surviving answer implies no write to any cell on its recorded path.
The first read must repeat, and equal values force the same next read
inductively, including termination and the full answer. Bucket aliases
cause extra invalidations only. Old stamps cannot match a fresh token
because each stored token remains alive while referenced. No stamp points
back to a result. The write probe touches one bucket. Dropping the
answer and serving a hit both require zero additional stamp lookups.
Without canonical indices, a write at -1 could alias the last cell through
a different bucket and silently violate the proof.

## Budget and switches

Let `r = rate`, `C = cap`, with positive integer parameters. Start with
zero credit. After each query deposit its effort, capped at `r*C`. A hit
can use the same effort because its direct path is identical. Charge r
credits for each trial start, stamp (including duplicates), overflow and
active write probe. Never borrow against the next query.

Try recording only on a repeated key whose previous effort lies between
`floor` and `credit // r - 2`, inclusive. The two reserved units cover
startup and an overflow. The upper endpoint is also the recording limit.
The first excess read replaces the recording hook with the ordinary
reader and finishes the same execution. Even nested subscripts resolve
the hook after their index is known. No partial trace can earn a hit.

For any consecutive interval with D reads under direct execution, let P
be the sum of the four charged event counts. Then
`r*P + ending_credit <= starting_credit + D` by summing the per-event
ledger. Thus `P <= D/r` from cold and `P <= C + D/r` across an arbitrary
switch. Defaults are r = 4, C = 128, floor = 8 and 256 buckets. A stable
key with exact cost n in [8, 126] and no writes needs at most
`ceil(4*(n+2)/n)` initial direct executions, then one trial before hits.
A same-key change in cost may require a fresh observation first.

## Costs and limits

Both runners copy N references and use the same indexed view. Reuse
starts with an empty dictionary. It keeps at most min(N, buckets) entries,
each with a small integer key and a token, plus one result and constant
policy state. The table grows only when recording. Dictionary costs are
amortized under ordinary hashing, including occasional resizing. Dropping
a large result can also release its storage.

For Q queries, W writes and H hits, both paths assign W cells. Reuse adds
Q key tests and credit updates, W liveness tests and Q-H admission
decisions and effort calls. It executes Q-H computations, once each.
The P events cover the additional recording and probing work, with
different costs per event. The bound applies to event counts only.
Using the shared view in place of plain list indexing also has a
dispatch cost on each executed read. The demonstration adds symmetric
read meters and diagnostic counters.

Break even when the work of the H omitted calls exceeds the fixed
policy costs, extra view costs if applicable, trial setups, stamps,
overflows, probes and retention costs. Cheap reads, alternating keys or
frequent invalidations can lose. The default budget cannot capture a
127-read path. Continuous writes to an unrelated cell in an
occupied bucket can prevent all hits. Larger tables reduce aliasing at
a space cost. The counts assume fixed-size integer operations and
constant-size outputs, as in the examples. Diagnostic counters can be
omitted if their growth matters over a long run.

## Evidence

Each application has three consecutive 40-query phases with a write
before every query. The first and last phases edit unrelated cells.

| Application | Middle phase | Direct reads | Reuse reads | Hits | Trials | Stamps | Probes | Buckets used |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Department invoice subtotal | Eligible amounts change | 11,520 | 4,512 | 73 | 12 | 1,152 | 84 | 96 |
| Earliest booking slot | New group sizes | 7,500 | 2,892 | 72 | 2 | 128 | 73 | 64 |
| Indexed graphics tile | 40 disjoint pages | 7,680 | 3,072 | 72 | 2 | 128 | 73 | 48 |

Billing reads 72 department codes plus one amount per match. Booking
reads through the first fitting slot or all 192. Rendering reads one
index and one palette entry per output byte. Each case hit 34 times
in the first phase and zero in the middle. On returning to repetition,
billing hit 39 times and the other two cases hit 38 times each.
Of 360 computations, 217 were omitted, saving 16,224 of 26,700 cell
reads. The 143 executions
incurred 143 effort calls. The budget charged 1,654 events including
all 230 write probes. Each of the 360 writes still tested liveness.
These totals concern the three constructed streams only.

In each of two hostile billing streams, all 6,144 direct reads remained
and 15 trials added 1,440 stamps plus 15 probes. One changes a dependency
on every request. The other changes only an irrelevant amount whose
bucket overlaps a dependency in an eight-bucket table. Recording every
execution would stamp 6,144 times in either stream. The separate new-key,
too-long and cheap streams never start a trial. On a sudden jump from
8 to 64 reads, recording stops after 8 stamps and one overflow.
A burst of 512 unrelated
writes incurs 31 probes before credit expires.

## Replay

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with CPython 3.10+. The harness checks complete answers in order, final
state, actual read counts and the credit inequality after each event.
The checks also compare directly against plain lists and enumerate
short streams with an indirect lookup, a nullable answer and aliases.

## Prior work

The ingredients are familiar from memoization, dynamic dependency
tracking in spreadsheets and self-adjusting computation, generation
tags, conservative invalidation and token buckets. The experiment
combines a single live read certificate with a shared budget for
recording and write checks. No novelty or timing claim is made.
