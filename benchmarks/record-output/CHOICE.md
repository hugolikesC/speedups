# Frozen selection for the full JSON test

**Use F for every test stream.** On the ten development streams, the sum of its medians was 6.052 ms. The runner-up B took 6.176 ms. The [rule](PLAN.md) picks the smallest sum without testing the gap for significance. These two are close. We will report both for comparison and keep the choice fixed across Python versions.

F reuses a sorted name lookup and escaped fragments, repairs small changes, consults a version index on likely moves and can switch to direct output on widespread replacement. See the [implementation](F/README.md), [exact selection](choice.json) and [development record](development.json). All eight methods passed adversarial tests on CPython 3.10, 3.13 and 3.15. The six test generators have been kept separate and unopened by the selection process.
