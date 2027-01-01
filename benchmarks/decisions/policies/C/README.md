# Reusing decisions with a protected interval

`policy.make(solve)` returns a callable for one ordered stream. Each request supplies a plain integer from zero through 2⁶³ − 1. The solver must be deterministic on fixed data. Its only use of the setting is through the six rich comparisons with plain integers on either side. Bounds may depend on earlier outcomes. The solver must neither retain the setting nor include it in the reply. Immutable replies may be false, unhashable or `None`.

## Why a different setting can reuse the answer

On an inference miss the solver receives a comparison probe. The probe starts with the whole legal domain. Every comparison narrows the inclusive bounds without excluding the requested setting. For example, a true `x < k` limits the upper endpoint to k − 1. A false one raises the lower endpoint to k. A true `x == k` or false `x != k` restricts both endpoints to k. Reflected comparisons such as `k < x` use the corresponding reversed operator on the probe. When x differs from k, the probe keeps only the side containing x. Thus observing `x != 12` at 9 can cover 11 while excluding both 12 and 13.

Every setting still inside the interval makes the same first comparison decision. Induction gives the same subsequent bounds, comparison results, execution path and answer. The retained interval is the connected component of that trace containing the request. Two such intervals that overlap must describe the same trace and component. A predecessor search by lower endpoint therefore needs only one upper-endpoint check.

## Admission and capacity

The current interval and a previously reused interval are checked first. A reused current interval becomes protected when the search moves on. A sorted index holds 127 learned replies. A circular queue references those same entries. Eviction skips the protected entry and gives other recently hit entries one extra turn. Lookup uses binary search. Insertion may shift the whole small index.

After four consecutive inference misses the evaluator starts calling the original solver on plain integers. It initially skips four probes, then eight, then sixteen, then alternates 31 and 32. During these pauses the two front intervals and one exact direct reply can end the pause immediately. A hit restores normal admission. The direct reply brings the maximum to 128. All storage belongs to one evaluator.

Run `python3 -B check.py`. The layout sweep needed 12 solver calls for 2,048 distinct widths. Shuffling 2,048 distinct unit bands required all 2,048 calls. These counts omit lookup, inference and storage costs. Cheap decisions may cost less than the wrapper. Long pauses can miss reuse outside the front intervals, and changing workloads can evict useful answers.
