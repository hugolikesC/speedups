# Small overflows and a matched loop

The [original loop](../chain/README.md) copies K entries on every overflow.
A stream of singleton lists cycling through K+1 IDs can trigger a full copy
on every request once the cache fills. The [alternative](../trim/README.md)
removes individual victims and repairs their probe clusters when there is
no need to shrink the table. Both keep the same answers over time.

## Questions fixed before measuring

- On the singleton cycle at K = 1,024, how much does avoiding those
  rebuilds save over chain on CPython 3.15? Compare both with a plain
  call per position and ordinary LRU. This is a deliberate stress case.
- How much do the conclusions change on the nine other [generated
  shapes](../confirmation/Q/README.md) and at K = 16, 64 and 256?
- Does trim help on the twelve familiar applications? Include both
  original seeds and both original capacities. Keep the new confirmation
  workloads out of this experiment.
- Does using a [matched C list driver](../tax/README.md) change the
  ordinary LRU and direct baselines? Python's list and map built-ins
  already use compiled iteration.

Test direct, built-in LRU, both corresponding matched drivers, flat,
chain and trim. Run all comparisons on CPython 3.15, 3.10 and 3.13.
Start with a fresh cache, use the complete cold stream timer and disclose
compilation and import exclusions. Use two warmups and fourteen balanced
measured rounds per stream. The grid uses a fixed deterministic order of
requests, with one random seed for method positions. Keep every loss.
Outputs and exact callback traces must match the independent references.

These are diagnostic measurements on controlled inputs. The separate
[confirmation study](../confirmation/PLAN.md) still evaluates chain.
