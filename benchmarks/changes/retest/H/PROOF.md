# Optimal retention with data-dependent reads

## What constitutes a version

Number the fixed request positions from 0 through `n - 1`, respecting frame order and request order. Write `q[i]` for the ID and `S[i]` for the state after all edits in its frame. The evaluator is total, deterministic and pure. For one direct call record the ordered history

```text
H[i] = ((key, exact type of value, value) for each read in call order)
P[i] = (q[i], H[i])
```

The page `P[i]` includes missing reads with value `None`, repeated reads and possibly an empty history. The result is immutable. One slot stores one page and its result.

**Certificate lemma.** A previous history for the same ID repeats exactly if all its recorded values, including types and absence, agree with the current state. Before its first read, the evaluator knows only the ID. After any matching prefix of answers, determinism forces the same next key or the same termination and result. Induction proves sufficiency, including the case of a branch that computes the name of its next key. Necessity follows by inspecting the answers in the two identical histories.

This lemma permits temporary divergence between uses. With eager invalidation, attach a revision to each recorded key. Increment it on every effective change, including deletions and edits in unrequested frames. Matching revisions then certify uninterrupted validity. A changed revision never returns, so an obsolete entry can be evicted immediately without losing a future hit.

A hit requires a resident certificate. Different histories may return the same result, but equality of results alone cannot certify a hit for an opaque evaluator. For instance, another pure evaluator could follow the identical read procedure and change its answer only on a particular ID and history absent from the stored records. All those records would still agree. The optimum is conditional on this certificate model. It excludes answer prediction, program-specific algebra, extra copies of evicted answers, prefetch and uncharged reuse of old outputs. The offline advice supplies only retention decisions.

## From saved calls to intervals

The cache starts empty. Each miss costs one evaluation. Eviction is allowed at any time. Insertion is possible only when serving that page. A hit can supply both an output and a retained entry. With bypass enabled, an evaluated result can go straight to the output.

For **latest**, let `i` be the immediately preceding request for the ID at `j`. Offer a link from `i` to `j` only if `P[i] = P[j]`. A request for a different version of that ID displaces the old version even when the new result is bypassed.

For **multi**, use the immediately preceding occurrence of the full page instead. Distinct versions of the same ID can coexist. Both constructions give at most one link starting and one ending at any position.

**Necessity.** If position `j` hits, its certificate must have been retained continuously from the preceding opportunity `i`. Eviction after `i` would leave no opportunity to recover the page before `j`. The latest rule additionally forbids a link across an intervening different version of the ID. The hit consumes one slot in every gap `t` with `i <= t < j`. Distinct links covering one gap require distinct slots. Consecutive links for the same page touch only at endpoints.

**Sufficiency.** For each selected link, retain its page from the left endpoint until the right endpoint. At a position use its incoming link if present, otherwise evaluate. End the incoming link and use the same result for any outgoing link. Release all other unneeded results. This realizes every selected hit and uses exactly the chosen gap occupancy. Latest links of one ID cannot overlap. Multi has no extra per-ID constraint.

For bypass and capacity `K`, write `x[i,j]` for a binary decision on each offered link. The exact problem is

```text
maximize     sum x[i,j]
subject to   sum x[i,j] over links with i <= t < j  <= K   for every gap t
calls        n - maximum
```

Without bypass, the requested page must occupy a slot during service, even on a miss. Only links with `i < t < j` survive straight through position `t`. An incoming and an outgoing link use the same requested page there. Thus the constraint becomes depth at most `K - 1` on `[i + 1, j)`. This also suffices between requests because at most one outgoing link starts at a position. Every adjacent link has empty interior and can be selected. A nonempty trace requires at least one slot.

## Exact sweep

Process the intervals by increasing left endpoint, removing ending intervals from the active set before adding a new one. Keep empty intervals. Whenever capacity is exceeded, discard an active interval with latest right endpoint.

To prove the rule, keep all unprocessed intervals in the set of remaining candidates. Inductively that set contains some optimum, and its depth before the current start `t` is feasible. At an overflow suppose an optimum uses the interval `F` chosen for removal. This optimum must omit some other active interval `G`. Exchange `F` for `G`. Before `t`, even the full remaining set fits. From `t` onward, every point covered by `G` is covered by `F`, since both are active and `F` ends latest. The exchange preserves feasibility and cardinality. If the optimum already omitted `F`, no exchange is needed. Each deletion therefore preserves an optimum. The final remaining set fits and is optimal.

In `_pack` right endpoints are unique. Expired entries left in the max heap have smaller ends than any live entry, so a removal at overflow always finds a live victim. Occasional rebuilding bounds the heap size by a constant times `K + 1`. Each rebuild takes linear time in the live size after sufficiently many insertions. After forming links, the sweep uses `O(n log(K + 2))` time and `O(n)` total storage including its plan, with ordinary dictionary costs. Tracing also pays for every read and for storing, hashing and comparing histories.

For latest and multi, unlimited storage saves every offered link. The smallest capacity attaining that value is the peak depth of all gap intervals. For compulsory service on a nonempty trace it is one plus the peak interior depth. The entire storage curve follows by repeating the sweep for capacities through that threshold.

## Keeping an older version on bypass

**Retained** permits one page per ID, with the option to bypass a conflicting request and preserve the older page. Start with the multi links and impose depth at most one per ID in each gap. The same necessity and replay arguments apply. A carried older version forces any conflicting request to bypass. Under compulsory service this is impossible, reducing the rule to latest.

For example, the sequence `A0 A1 A0 A1` gives two overlapping links with the same ID. With two slots and bypass, multi saves two calls, retained saves one and latest saves zero. Even resolving each conflict by removing the later finish can fail. On `A0 B C C A1 A0 B A1` with two slots, that rule drops B at position 2 and the second A version at position 4. Keeping B, C and the second A version instead saves three calls.

The code solves the retained variant exactly for small inputs. Ignoring per-ID limits gives an upper bound from the sweep. If that selection contains overlapping links of one ID, every legal solution must exclude at least one of the pair. Branch on those two exclusions. Otherwise the selection attains its bound. Prune a branch when its bound is no better than a feasible selection already found. A second upper bound comes from scheduling each ID separately by earliest finish. For one ID an earliest finish can replace the first chosen link without delaying any later link, and induction handles the rest. Packing this disjoint subset supplies an initial feasible solution. The search can take exponential time.

## When capacity applies only between frames

With free scratch during a frame, first collapse duplicate IDs within it. Each has the same state and history throughout that frame. Under latest retention, end all incoming links before starting outgoing ones. A hit can be used immediately and its output kept locally. Only links crossing a frame boundary consume capacity. Splitting a frame into incoming endpoints followed by outgoing endpoints cannot increase peak depth beyond the larger adjacent boundary count. Applying the ordinary sweep to these endpoints yields `frame_minimum`. Its baseline is the number of distinct ID requests summed over frames.

## Independent check

The oracle in `check.py` maintains the least cost for each reachable resident set. Charge one precisely when the page is absent. Enumerate all legal next subsets of the old residents plus the requested page. For compulsory service require the current page in the outgoing set. It can be dropped just before the next service with the same effect as immediate eviction. Keeping the least cost per state is sufficient because future choices depend only on that set and the remaining requests. A second enumeration uses whole frames as steps. Neither search constructs retention intervals.
