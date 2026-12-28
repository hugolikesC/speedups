# Testing plan reuse against tied optima

Plan reuse transfers to offline batches when tightening a constraint only removes feasible solutions and the objective of a surviving plan stays fixed. A certificate for one chosen plan can be much shorter than the interval over which its score remains optimal.

**A constant answer can still require a solve at every query.** The checker builds 64 two-edge routes through distinct intermediate vertices. Path i has capacity i and fee two. For weights 1 through 64 in order, the reviewed solver keeps the first cheapest path. Its certificate always expires at the current weight. The sweep made 18 witness calls and 46 ordinary calls, examining 6,176 edges. The endpoint control needed two solves. The competitor extended 128 suffix labels, rounded capacities to requested weights and sorted candidates. One surviving source label covers all weights. Preferring wider bottlenecks on equal fares would fix this example.

## Alternative methods

* Routes propagate fee and capacity pairs backward. At each vertex omit paths dominated by a cheaper or equally priced path with at least as much capacity. Extending a suffix cannot reverse dominance. Wide sets of incomparable labels can make this more expensive than a few individual searches.
* Scheduling sorts starts and ends once. At each tested gap, sweep starts and admit earlier finishes with a moving cursor. Each finish already has a score because its start preceded this one. This gives linear work per tested gap after sorting. The selected schedule's minimum separation skips covered queries. Ties can still shorten coverage.
* Signals first test whether the edges that can merge at the largest tolerance are disjoint. If so, each eligible pair saves exactly one segment independently. On both stepped fixtures this takes 95 adjacent differences, sorting 48 widths and 48 bisections. The reviewed sweep made 48 scans of 96 samples. Overlapping possibilities use greedy segmentation with a certificate and ordered threshold jumps.

Each method includes setup and restores the original query order. These are operation counts. They do not establish elapsed speed. Run `python3 -B check.py path/to/trial.py` to compare full values and types.
