# Reusing comparison decisions across nearby integer settings

A shipping service checks a package weight against the minimum and maximum weights of every carrier option. Two different weights can pass exactly the same checks. If a run proves that all its comparisons keep their outcomes between 128 and 191 grams, the service can reuse the full set of eligible options for any weight in that interval.

Call `query = policy.make(solve)` once for a fixed dataset, then use `query(x)` in order. Discard the callable at the end of the stream. The setting must be an integer from 0 through 2⁶³ − 1. The procedure must be deterministic and depend on that setting exclusively through the six rich comparisons with exact built-in integers in either order. Bounds can depend on earlier results. Answers must be immutable and independent of the setting except through those results. The engine trusts this contract. Arithmetic on the setting, identity tests, retaining it, side effects or changing the dataset can invalidate reuse.

## What a traced call proves

A proxy starts with the full closed domain. For a true `x < k` it caps the upper bound at `k - 1`. A false result raises the lower bound to at least `k`. For `x <= k` the corresponding limits are `k` and `k + 1`. Complementing these tests handles greater comparisons. Python reverses the ordering operator when dispatching a reflected comparison to the proxy.

Equality pins the interval to the sample on a match. For a mismatch, keep only the side of the excluded integer containing the sample. Thus a failed equality at 17 from a sample of 16 cannot authorize a hit at 18. Inequality uses the same update. The code checks whether an endpoint would tighten before shifting a bound, so even enormous integers outside the domain leave small stored endpoints.

Every retained setting yields the observed first comparison result. Inductively the solver reaches the same next comparison with the same bound and obtains the same result. This proves the answer for the whole interval, including the full domain when no comparisons occur. Two such intervals sharing a point must follow that point's trace and choose the same side of every exclusion. They coincide. A miss therefore adds a disjoint interval or an exact point. An ordinary integer call authorizes only its input.

## Deciding when to trace

Each miss calls the solver once. The engine compares the distance between consecutive misses with the most recently inferred or confirmed interval span, computed as upper minus lower. A new interval earns credit once when it serves a different argument or already covers the preceding miss. Credit restarts exploration. A single busy interval therefore cannot keep turning tracing back on for unrelated misses.

| Distance between misses | Trace while misses since credit are below | Trace after this many consecutive ordinary misses |
| --- | --- | --- |
| At most one span | 128 | 3 |
| Up to 128 spans | 32 | 7 |
| Farther, including singleton evidence | 4 | 31 |

The dry count starts at zero. A proof covering the preceding miss resets the count before counting the current miss. A step at most one sixty-fourth of the preceding step also triggers tracing. These choices give nearby traffic a longer trial and occasionally probe for changes during sparse traffic. They are heuristics. Only comparison evidence determines validity.

## Costs and limits

The last entry handles local hits. Other lookups use binary search over nontrivial intervals and a dictionary for points. Newly covered direct points can occupy redundant slots until eviction. A second-chance queue shares 128 entries across both indexes. A hit sets a reference bit. Eviction clears and rotates referenced entries until it finds a victim. At most 128 rotations and linear shifts of index references may be needed on a miss. The last entry aliases a resident record. No reply is hashed or compared. Space for 128 answers can still be large.

A trace pays for Python comparison methods and endpoint updates throughout a complete evaluation. Cheap procedures, long traces with little reuse, missing a change in locality, and scans just beyond capacity can all lose work. The engine has no advance knowledge of solver cost.

## Checked examples

Run `python3 -B check.py`. Direct counts one evaluation per query. Policy counts solver calls from a fresh engine. Traced is the subset using the proxy, measured by replaying with a counted constructor and checking the same answers and call count. The table excludes extra verification calls.

| Stream | Direct | Distinct settings | Policy | Traced |
| --- | ---: | ---: | ---: | ---: |
| 96 shipping options, ascending weights | 4096 | 4096 | 63 | 63 |
| Same weights shuffled | 4096 | 4096 | 63 | 63 |
| Repeating individual keys | 768 | 48 | 48 | 5 |
| Shuffled singletons | 4096 | 4096 | 4096 | 158 |
| Eight passes over 129 tiers | 1032 | 1032 | 1032 | 156 |
| Changing locality | 7360 | 4160 | 1015 | 104 |
| Interleaved scan and recurring tiers | 4608 | 2498 | 1566 | 114 |

Exact-key caching alone would miss every distinct shipping weight on its first pass. On the singleton and cyclic streams every query still required evaluation. These observations count calls and establish no elapsed-time improvement.
