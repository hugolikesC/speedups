# What changes at the last place?

[Read the short report](SUMMARY.md) · [See all seven jobs](RESULTS.md) · [Reproduce the comparison](PLAN.md)

The leading 408 lamps fit into 102 complete colour groups. The next place forces four new checks, even though it adds only one lamp. Three questions from the research notes led to this return to the same two application generators.

* [CW](../ties/updates/CW.json) asked how many arm lengths need to be checked for 408, 409 and 412 lamps. Both selective methods requested 408, 412 and 412 values.
* [CX](../ties/updates/CX.json) proposed making each arm-length calculation costlier without changing the result. Native gained more against an eager pair sort as the extra arithmetic increased. Its advantage over dictionary grouping shrank. Both selective methods avoid the same calls.
* [CZ](../ties/updates/CZ.json) proposed shortening 256 of 4,096 cabinet rails. This created two groups, both needed for a request of 409. Dictionary grouping beat the native engine in all 42 rounds of both rail jobs on each build, including the original single-group case.

The [frozen source and schedule](https://github.com/hugolikesC/speedups/commit/ebd911bdb64fef73f39c693f75c51423628926d6) preceded all 1,764 durations. The [raw 3.13](py313.json) and [raw 3.15](py315.json) records retain every observation. These are follow-ups on familiar examples. An independent process study separately tested [conference bookings](../rank-launch/RESULTS.md) at three nearby cutoffs.

## Check without timing

From this directory in a complete checkout, run `python3 -IBS boundary.py verify`. It rebuilds the examples, compares the reference orders and callback budgets and checks each reported figure. To collect fresh data, follow the [installation and measurement notes](PLAN.md) in a scratch copy.
