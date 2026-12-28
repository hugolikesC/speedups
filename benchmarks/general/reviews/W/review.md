# Shared failures under unequal check costs

**Verdict — a useful niche optimization.** The call bound holds. A simple
static order wins one test, and on another the paced method reads 16,898
samples against 640 for ordinary memoization. Every speculative prediction
in that second test is correct. A second budget can prevent the loss when
the work per check is known.

## New application and competitor

A manufacturing inspection panel holds a fixed window of signed readings
for each channel. A channel passes if its full sum is nonnegative. Each
candidate grade requires all its channels to pass. Requests arrive online
for one immutable panel at a time. Return the Boolean tuple in request
order, including duplicates. The caller observes neither failure identity
nor evaluation order. IDs have identical meaning across grades. Only the
window lengths and rules are known in advance.

Memo evaluates left to right with per-panel caches of channels and grades.
Front counts how many grades require each channel, then moves the largest
incidence-to-length ratio in each grade to the front, keeping ties stable.
It uses the same two caches. This favors cheap, widely shared decisions
without observing any outcomes. Plain uses shared pass and fail masks.
Paced adds the reviewed previous-failure hint and waits four ordinary
calls between probes on a panel. Cap adds the work limit below.

Run `python3 -B independent.py` with Python 3.10+. Entries give **callback
calls / samples actually summed**, including the first panel.

| Case | Panels | Replies | Memo | Front | Plain | Paced | Cap |
|---|---:|---:|---:|---:|---:|---:|---:|
| family | 32 | 1664 | 6336 / 6336 | 1216 / 1216 | 1856 / 1856 | 1476 / 1476 | 1476 / 1476 |
| rings | 32 | 1664 | 1536 / 1536 | 1536 / 1536 | 1212 / 1212 | 920 / 920 | 920 / 920 |
| costly | 65 | 128 | 130 / 640 | 130 / 640 | 68 / 578 | 68 / 16898 | 68 / 578 |
| useful | 16 | 576 | 4608 / 5120 | 4608 / 5120 | 4608 / 5120 | 2628 / 3140 | 2748 / 3260 |

In family, six groups of eight grades each share a final test. One group
passes, changing every four panels. Front saves 260 calls over Paced. In
rings, equal incidence defeats that ordering. Eight-channel windows overlap
and defects move every eight panels. Paced saves 292 calls over Plain.

## Why correct predictions can lose

Take an even number R of grades. Each requires a private one-sample test
followed by one of two shared H-sample tests, half the grades per test.
On the first panel ask all grades. Both shared tests fail and the private
tests pass. Two observed failures teach all R hints. On each of the next
R panels ask one different grade. Its private check now fails too. A
successful prediction resets the wait on the next panel, so all R probes
run, all fail as predicted and each displaces a one-sample rejection.

Memo reads 2R + 2H samples. Paced reads 2 + (R + 2)H. Their ratio grows
without bound as R and H grow together. Even one later request can cost
H against one. The table uses R = 64 and H = 256. This confirms the
original qualification about unequal costs and rules out inferring saved
work even from fewer calls and zero prediction misses.

## Improvement and proof

Keep the existing pacing rule. Reset two integers per panel. Let O be the
total cost of ordinary new calls and S the cost of speculative calls so
far. At the next unknown ordinary check p allow a proposed hint h only if

    S + cost(h) <= ceil((O + cost(p)) / 4).

On denial continue ordinary evaluation. Use positive integer costs, here
the actual number of samples per channel. No input values are needed for
the decision.

For any request prefix let B be the set of distinct channels reached by
Memo, with total cost C. All preceding tests of the current grade passed
before an ordinary call or proposed probe. Every ordinary call therefore
belongs to B. So does p, still unseen and distinct from all earlier calls.
Thus O + cost(p) is at most C at that decision. At the last admitted probe,
S including that probe is at most ceil(C / 4). Ordinary calls cost at most
C, giving **C + ceil(C / 4)** for every prefix. The original call bound
also survives. Before probe j there have been at least 4(j−1) ordinary
calls plus the distinct witness p in B. This proves the rounding even at
multiples of four.

In costly, Cap denies all 64 probes. Plain also solves this case without
hints. In useful, disjoint grades each end with a genuinely helpful
two-sample failure after eight cheap passes. Cap denies 195 opportunities
and spends 120 more samples than Paced. Estimated costs give a guarantee
only in those estimates. Neither bound covers runtime or side effects.

## Work beyond callbacks

- Each case starts cold. Rule incidences are 240, 384, 128 and 288 in
  table order. Front performs one count and one ratio comparison per
  incidence, plus a scan and replacement for each changed row. Only
  family changes rows, covering 240 entries. It keeps one row reference
  per grade and temporary counts per channel.
- Mask setup shifts and unions each incidence and stores a mask per
  grade. Each panel resets two masks. Bit operations can span the full
  channel universe. Paced and Cap also initialize one hint per grade.
  Cap adds two panel counters, one cost read per ordinary call and two
  per proposed probe, including denials. Widths come from the panel
  layout. Charge separately for obtaining them if unavailable.
- The program reports residual visits, logical lookups, result writes,
  hint reads and edits, probes, misses and denials. Memo and Front start
  two dictionaries per panel and eventually retire each written entry.
  Every method emits one Boolean slot per request. Shared input generation
  supplies 6336, 1536, 37440 and 5120 sample slots respectively. The
  oracle and counters are test instrumentation.
- On rings, Paced and Plain both compile 384 incidences. Paced uses
  1478 visits, 3702 lookups, 920 verdict writes, 252 hint reads and
  1297 edits. Plain uses 1783 visits, 3888 lookups and 1212 writes.
  Pacing pays only if its additional overhead net of those savings costs
  less than 292 one-sample callbacks. No elapsed-time conclusion follows.

The standalone replay checks every ordered tuple, one evaluation per
channel, saved replies after plan disposal and both prefix bounds at batch
boundaries. It also covers 1600 small two-panel combinations including
empty grades. A separate cross-check matched the reviewed implementation's
ordered calls, replies, state and counters for both original modes on the
four cases and 80 additional generated plans. Replaying singleton requests
checked every main-case prefix.
