# Predict one failing check and pay for mistakes from observed work

`GuardedAll(test, n, guard=3, budget=64)` evaluates the conjunction of
`test(row, i)` for indices 0 through n−1. Use nonnegative integer sizes and
guard lengths and a positive integer budget. Call the same instance once per
row, in order. Each result is a Boolean, including True for an empty list.
The checks must be total, pure and independent of evaluation order. Their
outcomes can be arbitrarily correlated. Only the Boolean is observable.
This excludes ordered diagnostics, reporting the first failure, side effects
and checks that need earlier checks for safety. Disjunction works by negation.

## Online decision

1. Run the first g checks in order, where g is the guard length capped at n.
   A failure here bypasses all prediction. Among surviving rows, remember the
   previous observed rejecting index, using n for a pass or cold start.
2. Each such index has one successor slot. Two consecutive observations of
   the same successor **from that index** confirm it. A disagreement replaces
   it with a tentative entry. This learns a cycle as well as a run. It keeps
   learning during direct execution. Only a confirmed index p strictly beyond
   the next check and below n can be promoted, and only with full credit.
3. Probe p once. If it rejects, emit False and remember p. It need not be
   the first rejection in direct order. If it passes, scan the original suffix
   skipping p. Without a probe, scan the whole suffix in order. Each index is
   evaluated at most once. Thus rejection always has a witness and acceptance
   checks every condition. The predictor retains only indices and control
   state and receives no phase labels.

## Deterministic loss bound

Write d and a for the direct and guarded callback counts on a row. A hit
costs g+1, at most d. A passing probe costs one extra call exactly when an
earlier check rejects. Otherwise its original slot would have been reached.
Hence a ≤ min(n, d+1), and a/d ≤ 1+1/(g+1) when d is positive.

Let H be the positive integer budget and L = max(0, a−d). Credit B starts at
zero and is capped at H. A harmful probe spends H. On an ordinary suffix scan
or a passing probe, the observed first failure or complete pass gives d
exactly, so replenish by d up to the cap. A guard exit or probe hit leaves
credit alone. In particular a hit earns nothing from its predicted position.

For every row, H·L + B_after ≤ B_before + d. Summing proves that **even the
sum of positive excess calls**, before offsetting any savings, is at most
floor(Σd/H) from cold start. A window starting midstream can inherit one more
mistake. Defaults allow at most 25% extra calls on a row and 1/64 in total.
There is no probability assumption or need to execute both orders online.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` with CPython 3.10+
from this directory. The demonstration compares all three Boolean outputs
on every row in order, checks for duplicate calls and checks the credit bound
after every row. The second command checks 123,012 combinations of small
failure masks, guard lengths, previous indices, signed predictions and credit
levels, including empty lists and a budget of five.

All examples have 64 checks. Counts are callback invocations. Last tries the
previous blocker first, unconditionally when it can change the order.
The first three phases share state across both abrupt changes. The four
phases from training through front failure also share state.

| Stream | Rows | True | Direct | Last | Guarded | Probes | Hits | Rows worse than direct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Range filter, repeated field | 128 | 0 | 7,808 | 188 | 683 | 125 | 125 | 0 |
| Unrelated records | 1,024 | 114 | 37,150 | 37,066 | 37,154 | 8 | 0 | 4 |
| Three-field cycle | 192 | 0 | 10,688 | 10,752 | 1,130 | 185 | 185 | 0 |
| Half-plane clipping | 320 | 64 | 16,640 | 7,520 | 8,630 | 180 | 180 | 0 |
| Text tag exclusion | 288 | 32 | 15,232 | 15,344 | 7,728 | 189 | 158 | 0 |
| Training | 3 | 0 | 192 | 66 | 192 | 0 | 0 | 0 |
| Hidden early failure | 128 | 0 | 512 | 128 | 512 | 128 | 128 | 0 |
| All pass | 128 | 128 | 8,192 | 8,192 | 8,192 | 1 | 0 | 0 |
| Front failure | 128 | 0 | 128 | 128 | 128 | 0 | 0 | 0 |
| Budget adversary | 960 | 0 | 4,096 | 3,011 | 4,159 | 63 | 0 | 63 |

The adversary repeats seven single failures at index 3 followed by four
pairs of failures at indices 4 then 3, one failure per row. Each period
costs 64 direct calls and leaves a confirmed 3 → 4 prediction. The first
row of every period after the first spends the full allowance. This nears
the aggregate bound and attains the row bound. In the hidden case, index 63
always rejects but index 3 also rejects. All probes hit and save zero calls.

## Costs and applicability

Setup fills n+1 table slots and stores a constant number of scalars. Each
survivor costs one table read, one previous-index write and at most one table
write and credit update. The script reports these as reads (also previous
writes), writes and refills. Scans count range-helper calls, including empty
ranges. Direct uses one per row. Last reads its previous index once per row
and reports its writes and scans separately. Traces and the other policies
are differential test instrumentation only. The online method uses O(n)
space and O(1+a) work per row for constant-cost callbacks.

The three record phases used 38,967 calls versus 55,646 direct and 48,006
Last. Against direct, the 16,679 avoided calls must pay for initialization
of 65 slots, 1,300 table reads and context writes, 989 table writes, 11
credit updates, 994 extra range scans and dispatch. At uniform callback
cost C, incremental overhead must average below 16,679·C/1,344 per row.
A single costly late predicate can outweigh many cheaper ones. The bound
concerns calls only. Cheap predicates, all-pass workloads and a good static
order can favor direct execution. Last won on clipping and the repeated
field. Unrelated traffic still incurred 979 table writes despite only eight
probes. Leave prediction disabled for such workloads when known in advance.

This draws on short-circuit evaluation, adaptive predicate ordering,
move-to-front search, transition prediction and token-bucket accounting.
The combination here charges only observable losses and never estimates
savings from a hidden first failure. No novelty or elapsed-time claim is made.
