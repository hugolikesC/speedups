# Derive a demand test from the decision routine

`transform(rows, tests, policy)` has the same inputs as `direct`. Rows are
ordered pairs of a cheap integer context and a payload. The unchanged
`policy(context, ask)` returns an integer label. Its only access to the
payload is `ask(i)`, the Boolean result of `tests[i] (payload)`. The caller
supplies no bounds, independence assumptions, selectivity estimates or
branch annotations. Separating the cheap context from the tests is required.

Use pure deterministic routines. The policy must terminate cheaply on
**every** possible Boolean vector, even impossible combinations, and use
indices in `0 <= i < len(tests)`. Contexts, labels and indices are exact
built-in integers. Tests must be total on their inputs. Only ordered output
values are observable. The order and number of test calls may change.
Both methods return the complete label list plus diagnostic counts.
Direct evaluation already short-circuits as written and memoizes each test
within a row.

## Discovery and validation

For one to three tests, admit the first 16 distinct contexts in a call.
Use direct evaluation on their first four rows. At the fifth occurrence,
run the ordinary policy on all hypothetical answer vectors for that context.
A fake `ask` returns bits and records the set of indices read. This needs
at most eight policy calls and zero payload tests. Other contexts and
unsupported widths use direct evaluation.

Build a decision tree over the remaining possible vectors.

1. If all labels agree, return that label without any further tests.
2. Otherwise consider only varying bits read by the direct policy on
   **every** remaining vector. Split on one such bit and solve both halves.
3. Memoize by the surviving vectors. Minimize their count plus the costs of
   the two children, with zero cost at leaves. Break ties by lower index.
   Decline the plan if its total equals the sum of direct read-set sizes.

A nonconstant node always has a legal split. Replay the deterministic
policy through its first read of an unfixed bit. All earlier answers are
fixed, so this read occurs for every surviving vector. Without such a read
the output would be constant. At runtime the true vector stays in the
chosen half. Every actual test is therefore in that row's direct read set
and is asked at most once. Equal total cost implies no possible savings
on any vector. The recurrence minimizes summed reads over all vectors among
trees with this per-vector subset guarantee. It makes no prediction about
the population mix.

## Cost and limits

For width k and policy cost P excluding tests, setup per recurring context
costs O(2^k P + k 4^k) with small integers and expected dictionary costs.
At most 3^k subproblems arise because each bit is fixed low, fixed high
or free. Their vector counts sum to at most 4^k. Temporary storage is
O(4^k) plus policy workspace. Only the selected tree of at most seven
splits per admitted context survives setup. No payloads or prior answers
are cached. Each supported row pays a lookup and either direct evaluation
or one branch per demanded test. Output storage is linear in rows.

Break-even requires the cost of omitted tests and avoided direct policy
runs to exceed discovery, lookup, maintenance and tree traversal costs.
For roughly equal-cost tests, divide that net overhead by the number
of saved calls to get the required cost per saved call. Cheap tests,
late hot contexts crowded out by early ones and short runs can lose.
Parity needs every bit. Five parity rows pay for eight extra policy runs
and 27 subproblems with zero savings. Unique contexts incur lookups but
avoid discovery. Omitting the read-set restriction can add work even
on a simple conjunction if the second test runs first when the first is
false. Comparing only all-zero and all-one labels fails for XOR.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` here. The first
compares complete ordered results against direct and hand-shortened policies.
Each positive example exercises every Boolean vector 16 times per context.
The tests scan 128 values each, using maxima for clipped color channels,
minimum slack for two depots and a courier, or token counts for document
tags. Contexts select the clipping threshold, express delivery requirement
or exported tag mask.

| Case | Rows | Direct tests | Automatic tests | Hand tests | Simulated runs | Tree steps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clipped channels | 384 | 1152 | 780 | 768 | 24 | 744 |
| Dispatch | 256 | 640 | 426 | 416 | 16 | 406 |
| Document tags | 512 | 1536 | 916 | 896 | 32 | 496 |
| Parity | 128 | 384 | 384 | — | 8 | 0 |
| Unique keys | 128 | 384 | 384 | — | 0 | 0 |
| Short parity | 5 | 15 | 15 | — | 8 | 0 |

The first three cases save 154,368 of 425,984 input element visits.
They also incur 1,152 cache lookups, nine inserts, 45 admission updates,
202 distinct subproblems, 505 label checks and 576 vector placements
across 141 candidate splits. The script prints the counters separately.
These are work counts on synthetic cases. The hand versions use fewer
tests because they already know the shortcuts.

The independent check enumerates the 12 possible three-bit query orders
with branch-dependent second choices for each of 256 truth tables and
256 short-circuit variants. It verifies ordered replies, per-row read
containment and minimum total allowed reads. It also tests width fallback
and cache saturation.

Related established ideas include partial evaluation, Shannon expansion,
Boolean decision trees, memoization and short-circuit evaluation. The
specific design here uses the policy's own simulated read sets as a
pointwise constraint on reordering. No novelty or elapsed-time claim.
