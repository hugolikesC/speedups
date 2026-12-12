# Retest of incremental methods

The [preregistered decision](https://github.com/hugolikesC/speedups/commit/edcfa90d4136413e49f1d3a429e13f943f4e3379)
chose E and specified no substitute after a correctness failure.
Before the new inputs were opened, a team testing the method on a tiny
dashboard [found a stale value](../README.md#later-failure-of-e).
The [reproduction](../check_dashboard.py) returned the same wrong value on
all three Python versions. **The primary method failed. There is no replacement
primary score.** The remaining methods are secondary comparisons.

The [six generator hashes](inputs.json) record the twelve new application
streams before running them. A supplementary pair from source history
has a separate digest in the method freeze. For the [original contract](../PLAN.md)
the initial mapping stays stable for the lifetime of each run. Every
visible change is supplied through an edit. A caller reusing the same
container for successive frames can replace its contents after a yield.

A new [validation control](V/README.md) checks whether the values previously
read for a request are a subset of the current snapshot. A field read while
absent is recorded explicitly. A failed validation replaces the old read
set even when the output stays equal. The measurement includes the cost of
tracking that history.
