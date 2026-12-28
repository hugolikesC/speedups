# Share final values across one job

A single call receives every frame. The planner uses the actual items and
replacement lists to choose a route. It runs no trial callbacks and keeps
no state after the call.

Equal frames throughout a job need one evaluation because repeating the
same absolute replacements leaves the fields unchanged. A single uniform
frame needs one final value, or just the first k positions for ranking.
Other single frames under 16 positions use direct evaluation.

For the remaining jobs, one dictionary collects all distinct source keys.
If more than three quarters of the positions are distinct, the planner
drops the dictionary and evaluates directly. Otherwise a plain job fills
that same dictionary with final values, then gathers by position with
`itemgetter`. A watched job can do this too if no field differs from the
state established by the first frame. The two cutoffs are heuristics.

## Changing fields

A job with reuse and changing fields replaces the temporary key dictionary
with a demand-filled cache. Only fields with a replacement different from
their first-frame value need a record of readers. An unread field starts
with no subscribers. A single source key fits directly in the record,
including key zero. A second distinct reader promotes it to a set.

The cache records actual reads, including branch selectors. On an effective
replacement, it evicts the recorded keys before answering and clears that
field's subscriber list. If a cached key survives, every value read in its
last evaluation is unchanged. Determinism forces the same sequence of reads
and the same result. Old subscriptions on other fields can cause extra
evictions after a branch change. They cannot keep a stale answer alive.

An unchanged valid batch reuses its reply. Ranking a changed batch can
also reuse the previous order when its complete final value vector agrees.
Otherwise the first maximum or a stable descending sort of position indices
keeps ties in input order. Duplicate keys still occupy separate positions.

## Costs and limits

For N positions, B frames, F fields and C replacements, planning and
gathering take expected O(N + B + F + C) work under ordinary hash costs.
Callback work and integer widths are additional. Tracking and invalidation
add expected O(R) work for R field reads because each discarded subscription
requires an earlier read. A fresh ranking of n positions costs O(n) for
one winner and O(n log n) otherwise.

Apart from replies, storage is O(B + F + U + E + M) references for U
distinct keys, E retained field and key pairs and a largest frame of M
items. A changing job can retain obsolete pairs until the field changes
or the job ends. A large edit can invalidate nearly every key. On cheap
or mostly distinct inputs even building the temporary dictionary may cost
more than it saves. Distinct sources with equal intermediate scores still
call the final transformation separately.
