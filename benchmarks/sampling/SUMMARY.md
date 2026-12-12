# How many keys should you check before reusing results?

If jobs with the same key have interchangeable answers, a table lets you run one job per key. Building it costs work. How many keys should you read before committing to a route?

**Two probes can help. To make worst expected waste a vanishing fraction of direct work, the free probe budget on a batch of n jobs must grow faster than n / log n.** This growth also suffices. Even adaptive probes face this limit.

## What counts as waste?

Count work in callback units. For n jobs with k distinct keys, direct execution costs n. Full grouping costs k plus a known table charge hn, where h is fixed strictly between zero and one. A policy reads up to q keys, then chooses one route. Its regret is the work above the cheaper route for that batch.

Fix the batch before drawing random numbers. Average regret over those draws, then take the worst batch. The model assumes equal callback costs, arbitrary multiplicities and no clues about unread keys.

## A small game with an exact answer

Take eight jobs, a table charge of two and three free probes. A deterministic policy can be shown three different keys wherever it looks. The five unread positions could be new keys or copies of the first. The best deterministic policy risks two units.

Pick three different positions uniformly. Group on any match. If all three keys differ, group with probability 4/11. The table shows worst expected regret.

| Policy | Extra work |
|---|---:|
| Always direct | 5 |
| Always group | 2 |
| Group on a match in the first three | 3 |
| Best coin with no probes | 10/7 |
| Best coin after three fixed probes | 6/5 |
| Group only on a match in a random triple | 8/7 |
| Random triple with the 4/11 coin | 8/11 |

Why keep the coin? With four pairs, 32 of the 56 triples have three different keys. After a random shuffle and relabeling, such an observation looks exactly like three keys from an all-distinct batch. Choosing the wrong route costs two units in both cases. The coin balances both risks. No three-probe strategy can do better. The checker verifies the bound on all 4,140 equality patterns.

Flip the coin first and read three keys only if it loses. This preserves the odds using 21/11 reads on average. Against the best no-probe coin this raises the break-even fee per read from 18/77 to 18/49.

Other policies help at higher costs. At a fee of 1/2, the optimal worst expected regret is 29/21. Draw uniformly from 63 tickets. On 40 tickets, group immediately. On 16, go direct. On seven, inspect a uniform pair and group only if the keys match. At a fee of 5/7 or more, the no-probe coin is optimal. The first key alone cannot distinguish all equal from all different after random relabeling.

## What changes at scale?

In map-limits, 576 fixed probes miss 3,584 repeats. Checking 64 initial keys and three random tail keys, then grouping on a match, cuts expected callbacks from 4,160 to under 583. Mixing a random pair test with an immediate decision can cut worst expected regret by order √n compared with the best no-probe coin. With ⌈√n⌉ uniform probes, grouping on any match keeps expected callback counts within a constant factor of full grouping. That comparison ignores table costs.

To account for the table, estimate k from the counts of sampled keys seen once, twice and so on. A variance bound controls the chance of a wrong decision when the cost gap is large. A matching lower bound hides different distinct counts behind nearly identical observations.

With a fixed positive price per probe, the smallest worst expected excess work grows on the order of n log log n / log n. These are modeled costs. Constants can be large. Measure callback cost, hashing, sampling and memory use in the application. A policy that can change course during execution faces a different problem.

Run `python3 -B check.py` with Python 3.10 or newer. The [proof and usage guide](README.md) explains the assumptions, probability bounds and exact checks.