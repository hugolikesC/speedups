# Worker allocation and league standings

Run `python3 -B check.py` with Python 3.10 or newer. The two synthetic workloads use only the standard library. Each call to `workload.cases(seed)` creates independent streams with a private integer generator.

Each case contains `(initial, nodes, targets, frames)`. Start with the input tuple and replace the specified inputs at each frame, beginning with an empty edit. Each node calls its function with the values of its parents in order. Input indices precede computed indices. Return every target in order for each frame. All values are signed integers and every node contributes to an output.

| Case | Inputs | Nodes | Longest path in callbacks | Targets | Frames | Full evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `render-queue-allocation` | 108 | 422 | 21 | 122 | 97 | 40,934 |
| `rotisserie-standings` | 156 | 853 | 7 | 144 | 57 | 48,621 |

## Render queues

Twelve independent worker pools dispatch ready jobs from eight priority queues each. Each input block gives online workers followed by the eight job counts. Each queue reserves up to one eighth of the workers, rounded down. Queues then take spare workers in priority order until all workers or all jobs are assigned. The output lists all 96 grants in pool order, 12 idle counts, 12 waiting counts and the two fleet totals in that order.

Events change one pool at a time. A batch can move between two queues, and a pool drains for maintenance before returning. Polls and repeated notifications can leave every input unchanged. Each frame describes a dispatch plan. Execution time, preemption and worker migration are outside the model.

## Rotisserie standings

Twelve fantasy baseball teams start with two weeks of cumulative statistics. Each of the next 56 daily updates replaces all counters that grew. The 13 inputs per team are runs, home runs, runs batted in, steals, wins, saves, strikeouts, hits, at bats, earned runs, hits allowed, walks allowed and outs pitched.

The first seven counters score directly. Batting average uses hits per at bat, rounded to thousandths. Earned run average is `27 × earned runs / outs`. WHIP is `3 × (walks allowed + hits allowed) / outs`. Both pitching rates round to hundredths and favor smaller values. All rounding uses half up before comparing teams.

Each pair of teams shares one comparison per category. Places earn 1 to 12 points from worst to best. Ties split the occupied places equally. The graph reports twice the points so half points stay exact. Targets list ten scores per team in the order above, then 12 team totals and 12 gaps to the leader. The daily counters are synthetic aggregates. The fixed pairwise graph represents scoring formulas and makes no claim of being the fastest way to rank teams from scratch.

## Verification

The checker independently hands out workers one at a time and ranks teams by sorting. It checks every frame, graph reachability, callback results, deterministic regeneration, a priority example and a tie at a rounding boundary in each of the three rates.

| Seed | Case | Input changes | Nodes with a changed parent | Nodes returning a changed value |
| --- | --- | ---: | ---: | ---: |
| 1 | Queues | 97 | 997 | 643 |
| 2 | Queues | 97 | 974 | 624 |
| 1 | Standings | 6,823 | 37,887 | 8,228 |
| 2 | Standings | 6,833 | 38,096 | 8,627 |

These counts sum consecutive-frame differences. Each node counts at most once per transition in each column. Full evaluations include the initial frame. Many daily statistics move without reversing the order of two teams. The counts describe that behavior without estimating runtime.
