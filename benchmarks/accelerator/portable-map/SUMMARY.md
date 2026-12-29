# Detecting repetition after the first block

A fast path for repeated values is useful only if the program turns it on at the right time. The original portable map examines the start of each tuple. An expensive example can look unpromising at first, with every key different, then spend half its time working on the same small set. We asked whether another portable method could notice that change within one call and still handle an entirely fresh batch well.

The [comparison](PLAN.md) began with 99 proposals. Each receives a pure function and a tuple. It must return an exact tuple of the answers in order. Only a homogeneous input of plain integers, text or bytes can use shared answers. Arbitrary objects and mixtures require ordinary calls. This guards against cases where equality hides a difference that matters, such as the integer one and the Boolean true. The procedure also checks callback exceptions, deliberately colliding keys, false answers, empty batches and state leaking across calls.

## Pick once, then keep the choice

All 99 passed both probe runs. Each faced 324 development batches on CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. We ranked them by the sum of all elapsed nanoseconds across the two builds. The five leading entries, in order, were CF, CA, CP, CL and F. Before measuring the remaining 72 applications, we locked this list, the development results and the rule for the primary comparison. The headline belongs to CF even if another method later looks better.

[CF](entries/CF/candidate.py) checks the item types and inspects adjacent pairs spread across blocks of up to 1,024 positions. It can postpone a direct prefix while looking for a block worth grouping. If none appears, a single ordinary map can handle the job. Once it finds reuse, a dictionary retains up to 4,096 keys for the call. When a block starts with a known value, it can try to gather the whole block from the table. A missing key cancels that lookup attempt before any application callback runs for that block.

## What transferred

Across 2,592 confirmation batches per build, the original portable method took 1.700 and 1.756 seconds. CF took 1.559 and 1.518. The ratios were **1.090× and 1.157×**. When repetition arrived in the second half, the ratios climbed to 1.251× and 1.575×. Fully unique inputs went the other way. CF took about 4.8% and 2.0% longer. The time spent checking for opportunities has to come from somewhere.

CF beat the original portable method on 1,484 and 1,502 individual batches. Against a direct expression it won fewer than half the calls, despite saving substantial total time. Against an ordinary dictionary its aggregate ratios were 1.027× and 1.140×. The authors' specialized methods still used less than half as much time in total on both builds.

## Why the fastest total is insufficient

The largest absolute loss against the original method came on a football standings calculation. For 4,096 records on Python 3.13, CF took 112.30 milliseconds against 10.05. On two other seeds with the same shape, CF took 7.43 and 5.61 milliseconds and won both. These recordings cannot distinguish an algorithmic delay from interruption by the host. We retained all three in the published measurements.

A pause interrupted the first Python 3.15 confirmation before it produced a complete archive. The fixed schedule ran again from the beginning. We kept the complete 3.13 recording, verified both final archives and replayed each job without taking a new time.

Each clock covered the complete call in a running interpreter. The code and caller inputs were ready. Every returned position was checked afterward. The applications were already known from an earlier study, and some contributors had written an application. Holding back their timings for selection leaves open the question of transfer to a new workload. Use the [full results](RESULTS.md) and [recording history](README.md) before deciding whether to test this idea in a production wrapper.
