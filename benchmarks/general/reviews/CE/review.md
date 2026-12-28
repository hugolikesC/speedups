# What a saved Boolean test is worth

**Verdict — a useful niche optimization.** The reviewed transformation
preserved every ordered label and the per-row read restriction in these tests.
It helped when an eager policy repeatedly evaluated three expensive checks.
The reduction in Boolean calls can greatly overstate the reduction in data
scanned. A simple hand rewrite also avoids discovery entirely.

## Build routing

A package needs the current runtime if any dependency requires level 11 or
higher. It can run if some worker in the selected pool has at least four free
slots. The policy returns the requested profile ID on success and −1 otherwise.
Three `max` operations scan a manifest of length W and two pools of length
S = 8. Each input element is visited once per invoked test. The original
policy computes both pools and the runtime test eagerly.

Two independent short-circuit baselines return the same labels. **Selector**
checks the manifest and then just the chosen pool. **Agreement** checks both
pools and consults the manifest only when their answers differ. No policy
assumes that the pools usually agree.

| Input | Rows | W | Direct | Selector | Agreement | Reviewed | Weighted |
|---|---:|---:|---:|---:|---:|---:|---:|
| Short manifest, balanced | 260 | 1 | 4420 | 2340 | 4290 | 2372 | 2372 |
| Long manifest, balanced | 260 | 256 | 70720 | 68640 | 37440 | 68672 | 37952 |
| Pools agree | 260 | 256 | 70720 | 68640 | 4160 | 68672 | 5184 |
| Pools disagree | 260 | 17 | 8580 | 6500 | 8580 | 6532 | 8580 |
| Selector already used, pools agree | 260 | 256 | 68640 | 68640 | 4160 | 68640 | 68640 |
| 16 cold profiles then one hot | 276 | 256 | 75072 | 72864 | 4416 | 75072 | 75072 |
| 16 profiles, five rows each | 80 | 17 | 2640 | 2000 | 1824 | 2512 | 2470 |

The table counts actual input element visits. The first two rows save
exactly 256 of 780 probe calls and 2048 element visits each under the
reviewed method. Those visits represent 46% of the first input's scan work
and 2.9% of the second's. The balanced inputs cover each possible vector
32 times after four warm-up rows.

## A failing family and an improvement

For the eager policy every split is eligible. The reviewed objective chooses
the selector first because two probes suffice for every vector. Agreement
also uses two probes on agreeing pools, with work 2S versus W+S. Their
ratio (W+S)/(2S) grows without bound as W grows. Both respect the eager
policy's read sets, and both are correct even if the next pools disagree.

The independent implementation represents sets of vectors as small integer
masks. It accepts one positive price per test. Charge each legal split its
price times the number of remaining vectors, then add the two optimal child
costs. The original read-set rule stays intact. Each remaining vector pays
the split price exactly once, so induction gives the minimum total price
over equally weighted vectors. Equal prices reproduce the reviewed choices.
The optional prices here come from three declared scan lengths, with no
payload sampling. Unknown or variable costs limit the improvement.

On uniform vectors agreement costs 2S+W/2 and wins when W > 2S. The mixed
order of one pool, selector, then the other pool if needed costs W+1.5S.
With actual agreement fraction p, the break-even condition for agreement
is **pW > S**. The disagreement row shows the hazard of assuming uniform
traffic. For the already short-circuited selector, only the manifest is
always read. Both planners correctly decline. The hand agreement baseline
then reads an extra pool outside the permitted set, so it is only an
output-equivalent comparison in that row.

## Discovery, maintenance and checks

* Each of the first four cases pays 260 cache lookups, one insert, five
  admission updates and one plan installation per planner. Four direct runs
  make 12 probes. Discovery runs the policy eight times with 24 simulated
  asks, 27 states and 21 splits. The reviewed solver checks 64 labels and
  makes 84 vector placements. The mask solver makes 43 memo queries, 39
  candidate checks, eight label-group updates, 21 split price products and
  three price products to check whether to decline.
  Both retain a single tree. The hand methods have no discovery or cache.
* On the long balanced input the weighted plan takes 640 tree steps versus
  512 reviewed, spending 652 real probes versus 524 including warm-up.
  It saves 30,720 element visits relative to the reviewed plan. When the
  pools agree, both use 524 probes but their visits differ by 63,488.
* The crowded input incurs 276 lookups and 16 inserts and updates per
  planner, with no builds. On the brief input the reviewed solver saves
  only 128 visits while paying for 128 simulated policy runs, 384 simulated
  asks, 432 states, 336 splits, 1,344 placements, 80 cache lookups,
  16 inserts, 80 updates and 16 plan installations. These units are
  reported separately because their elapsed costs vary.

Run `python3 -B independent.py` with CPython 3.10+. To compare with the
reviewed implementation, put its directory on `PYTHONPATH` and add
`--compare`. The comparison checks full integer lists in order, no repeated
probe on any row, containment in direct read sets for both planners, matching
uniform traces and shared counters, and retained lists after later batches.
The weighted approach uses established cost-sensitive decision tree ideas.
No timing or novelty claim is made.
