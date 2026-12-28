# Review of budgeted dependency tracking

**Verdict — a useful niche optimization.** A stable query with moderate
read volume and unrelated writes can skip almost all computation after
admission. The bound controls recording and probing events. It leaves out
fixed policy overhead and the cost of each event. Even a repeated query on
a stable path can save zero work under ordinary indexing patterns.

## Independent transfer

A conveyor simulator follows editable successors and travel times. It
returns the complete ordered tuple of (next station, cumulative time) after
each leg, including repetitions. Each of 256 stations owns two integer
cells. Normally a trip takes 48 legs around a 256-station ring. The cycle
case takes 96 legs around three stations. The normal estimate is twice the
reply length. All writes are mediated and all reads use canonical indices.

`independent.py` runs each policy from cold on identical events, without
looking ahead. An event is a one-element query tuple or an address/value
write. Direct replay is the oracle. The independent **validate** competitor
records the exact distinct inputs of every miss. After writes, the next
same-key query compares those cells in first-read order, stopping on a
difference. It has no write probes or effort callback. Without intervening
writes it can reuse immediately.

**Stamp** models the reviewed defaults. **Exact** changes only the bucket
count to the number of cells, eliminating aliases. **Repair** is the change
below. The table counts all integer cell reads, including validation or
repair reads after the plus sign. Marks and probes are separate dictionary
operations. Q/W counts queries and writes.

| Case | Q/W | Direct | Validate | Stamp | Exact | Repair | Repair marks/probes |
|---|---:|---:|---:|---:|---:|---:|---:|
| quiet | 64/64 | 6144 | 96+6048 | 576 | 576 | 576 | 96/58 |
| alias | 64/64 | 6144 | 96+6048 | 6144 | 576 | 576 | 96/58 |
| late | 64/64 | 6144 | 6144+6048 | 6144 | 6144 | 6144+15 | 1440/15 |
| undo | 64/128 | 6144 | 96+6048 | 6144 | 6144 | 576+116 | 96/116 |
| visible | 64/64 | 6144 | 6144+126 | 6144 | 6144 | 6144+15 | 1440/15 |
| mixed | 64/196 | 6144 | 384+5763 | 6144 | 6144 | 864+119 | 384/177 |
| cycle | 64/64 | 12288 | 192+378 | 12288 | 12288 | 12288 | 0/0 |
| storm | 7/512 | 672 | 96+96 | 672 | 672 | 672 | 96/46 |
| switch | 64/0 | 6144 | 6144 | 6144 | 6144 | 6144 | 0/0 |
| low | 64/0 | 6144 | 96 | 6144 | 6144 | 6144 | 96/0 |

- Changing unrelated address 401 permits 58 stamp hits. Changing equally
  unrelated address 257 aliases address 1 and eliminates all hits. Both
  cases use the default 256 buckets. Exact addressing fixes this loss.
- Changing the last successor defeats every policy. Validation incurs 6048
  extra reads. Alternating query keys also defeats all one-answer policies.
- On the short cycle the 192 reads touch six distinct addresses. Admission
  caps the recorded path at 126 reads, so all budgeted policies decline.
  Validation needs 570 total reads and 192 marks. A burst of 512 unrelated
  writes exhausts stamp credit after 47 probes, while validation waits
  until the next query.
- With the legal lower bound 8 for a 96-read trip, even an entirely
  write-free stream gives 12 overflows and no stamp hits. Each trial starts
  with 40 credits, spends 40 on startup, eight marks and overflow, then
  earns eight again. The fixed reserve limits wasted effort but cannot
  guarantee progress.

## Improvement for temporary edits

Record a map from each distinct read address to its original value on a
complete trial. Maintain a count of watched cells that currently disagree.
For each watched write, before assigning it, add
`int(new != original) - int(old != original)`. An address contributes at most
one even if it was read repeatedly. A same-key query can reuse exactly when
the certificate is live and the disagreement count is zero. On a miss drop
the old snapshot and execute normally. A partially recorded path is never
eligible.

The count starts at zero and each update replaces exactly one contribution.
When it returns to zero, every original observation agrees. Determinism then
forces the entire trace, including branches and indirect addresses. A
temporary reroute can be reversed safely before a read. A query **during**
the reroute still receives the changed journey. The undo and visible rows
exercise this distinction.

Repair reserves eight credits before a live write or expires the snapshot.
It spends four on a probe and four more only for a watched old-value read.
The original credit argument therefore also covers these extra reads.
Releasing the map and updating the count have additional costs. Repair
keeps at most 126 entries and one answer. Validation can hold all N entries.
Stamp and exact can retain stale tags up to 256 and N respectively.

## Accounting and limits

Every policy copies 512 cell references, assigns W writes and returns Q
answers. Each executed trip constructs one pair per leg. Stamp, exact and
repair add Q key and credit decisions, W liveness tests and Q minus hits
effort calls. Validation marks writes with a flag. Each mark is one table
assignment, including duplicate reads. Each repair old-value read adds two
value comparisons and a count update. Validation uses one comparison per
extra read. The program reports trial starts, overflow, probes, expirations,
peak entries, entries cleared and final retained entries separately.
Retained entries are released at teardown. The harness alone saves the
whole answer history.

In the mixed stream four permanent time changes accompany reroutes,
reversals and aliasing writes. Repair skips 55 of 64 computations. Its
four trials, 384 marks, 177 probes and 119 old-cell reads cost 684 charged
events. It clears 288 entries and retains 96. Stamp makes 15 trials,
1440 marks and 15 probes with no hits. Validation skips 60 trips but
checks 5763 cells. A saved computation may still matter at equal cell
counts because it avoids building the journey.

Use repair when the avoided computations justify the extra comparisons,
table maintenance and admission costs. On alternating keys or durable
changes, direct execution avoids these costs. On long traces with few
distinct dependencies, query-time validation deserves a trial. These
are synthetic operation counts and establish no elapsed-time result.

Run `python3 -B independent.py` with Python 3.10+. Checks compare every
reply in order and after engine disposal, final cells, actual per-query
reads and budget totals. They include 4096 short continuations with
nullable results and nested reads, and a branch that grows during a trial.

A separate cross-check against the reviewed implementation matched the
stamp and exact rows on replies, read counts, final cells, credits and
certificate counters. The reviewed policy also matched all short
continuations and the growing branch. Its example diagnostic `compare`
asserts exact effort, so it rejects the legal lower estimate in the low
case. The policy itself returned correct replies. A lower-bound diagnostic
should check that effort does not exceed direct reads, then compare actual
miss reads with direct reads independently.
