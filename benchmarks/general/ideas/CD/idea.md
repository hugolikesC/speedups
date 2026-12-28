# Bound reverse demand analysis by the operations it keeps

A failed attempt to eliminate a step costs a probe **and** the step itself.
A successful probe replaces the step. Charge only the former against a
fixed quota. Restart the analysis in small contiguous panels so a long
tail of indispensable work cannot exhaust the quota for the entire program.

## Contract

The input is a known, random-access sequence of operations over a small
fixed set of slots. Only an ordered tuple of final slot values is observable.
Repeated outputs are allowed. Values are immutable. Operations are total,
deterministic and free of external effects, including on intermediate states
where some dead values differ. Each `apply(state)` updates a private list
of slots and returns its observed payload count, used only for reporting.
Slot indices are zero-based. Panel size and quota divisor are positive
integers. Each operation also supplies two pure mask methods.

* `writes()` covers every slot the operation could change.
* `before(live, writes)` returns sufficient input slots. Any two states
  agreeing there must agree on the live slots after the operation.
  A conservative rule is to remove unconditional replacements from
  `live`, then add all potentially read slots, including branch inputs.

For example, a stock transfer may fail. Treating its potential destination
as unconditionally replaced loses an earlier count of 7 when the source is
empty. `Stock.before` retains both balances. Opaque paint replaces covered
pixels, while translucent paint depends on the old pixel at each live
position. Smoothing replaces a series and needs its source.

## Execution and proof

Use panels of up to 128 steps in forward order. Require all slots at the end
of each intermediate panel and the requested slots at the end of the last.
Scan each panel backwards. Skip a step whose write mask misses the live set.
Otherwise stack it and compute the preceding demand. If demand becomes empty,
discard the entire unexamined prefix. After retaining floor(panel length / 8)
steps, execute any still-needed prefix directly. Replay the stack in original
order. A zero allowance bypasses analysis.

A skipped step leaves every demanded slot unchanged. A retained step obeys
the agreement condition above. Backward induction therefore allows any prefix
result agreeing on the residual demand. Direct execution supplies that result,
and empty demand permits any state. Each intermediate boundary consequently
matches the direct state in full. Final projection from the requested indices
preserves order and duplicates.

## Accounting and break-even

Let N be the number of steps, V write-mask probes, K retained steps, P
uninspected steps discarded and A actual payload calls. Each of the V−K
successful eliminations saves one call. Therefore

    A + V = N + K − P ≤ N + floor(N/8)
    A + V + K ≤ N + 2 floor(N/8)

The second bound counts all three callback types. Neither bounds elapsed
time. On dense inputs V = K ≤ floor(N/8). V can reach N when skips pay
for most probes.

Both paths copy the slot references once and project the final tuple.
Analysis additionally builds a full mask and combines one bit per requested
index, including duplicates. Each probe constructs a write mask from existing
operands and tests intersection. Each retained step computes an input mask,
pushes a reference and replays it once. Allow loop and stack setup per panel,
indexed access for unsliced prefixes, and at most 16 stacked references plus
a few masks. No dependency graph, precomputed masks or persistent cache is
required. Empty demand returns immediately. Mask cost grows with word count
for large slot spaces. The examples use at most 64 slots.

Break-even requires the actual avoided payload cost to exceed V probe costs,
K input-mask and stack costs, plus setup and extra traversal. For two selected
series this trades 42 smoothing calls for 48 probes and 6 retained-step
updates. Cheap payloads or expensive dependency discovery can lose. Use the
direct loop for known dense plans or when cheap safe masks are unavailable.

## Deterministic checks

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10+.
Every mode checks the complete requested tuple against direct execution.
The default panel results below give executed / direct counts. Payload units
are pixel positions, bin reads plus writes, or output samples.

| Program | Calls | Payload units | V | K | P |
|---|---:|---:|---:|---:|---:|
| Redraws | 143 / 512 | 2,336 / 8,240 | 31 | 31 | 369 |
| Blends only | 512 / 512 | 8,192 / 8,192 | 64 | 64 | 0 |
| Stocktake | 12 / 128 | 24 / 443 | 12 | 12 | 116 |
| Transfers only | 128 / 128 | 458 / 458 | 16 | 16 | 0 |
| Two series | 6 / 48 | 384 / 3,072 | 48 | 6 | 0 |
| All series | 48 / 48 | 3,072 / 3,072 | 6 | 6 | 0 |

The controls isolate two failure modes. Limiting probes to six in the sparse
series case leaves 43 calls. Charging only retained operations leaves six.
One global quota of 64 retained steps runs out in the translucent tail of
the redraws and executes all 512 calls. Restarting in panels saves 369.
Unlimited analysis needs only 133 calls there, but stacks 512 references
on blends alone. The blends-only, transfers-only and all-series cases
save no calls and incur overhead.

Panel boundaries can obscure dead work. In a 16-step panel with two retained
steps allowed, an opaque reset followed by two blends lies just beyond the
quota. All 16 execute. Moving the reset one place later leaves only two calls.
The checks reproduce this cliff and enumerate all four-step programs over
four stock operations with different projections and budgets.

## Related techniques

This uses familiar backward liveness analysis, dead-store elimination and
program slicing. Related application techniques include occlusion culling,
snapshot-based log replay and demand-driven column pruning. The experiment
isolates quota choice and panel restarts. It makes no novelty claim.
