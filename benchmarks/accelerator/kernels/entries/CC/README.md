# Stable top-k with a bounded reserve across short scans

A fitting frame keeps its ordered keys and either the full reply or an array of final scores and a ranked prefix. Every emitted reply is a tuple. Equal-length replacements can reuse the ranking by comparing **scores at positions**, even if the underlying keys changed.

## Two cutoffs

Order each position by its negated final score and then its index, smallest pair first. Fresh selection retains the first B pairs, where B is k plus between 4 and 32 extra positions, capped at the frame length n. A heap selects a short prefix. Larger prefixes use a stable descending sort. Two boundaries serve different purposes.

* The kth pair tells whether a sparse edit could change the reply. If both the old and new pairs are worse, that edit only needs to maintain the underlying data.
* The last retained pair is an inclusive boundary for the reserve. If all positions fit, there is no boundary. Otherwise every omitted pair is strictly worse. Remove each old pair inside this boundary and insert its replacement if it qualifies. Freeze the boundary through the whole batch, including ties. Trim excess pairs and tighten the boundary only after all edits.

If fewer than k remain, select afresh. Otherwise every omitted position still ranks behind every retained position. A declining winner can therefore promote a runner-up even when the new kth score is lower. For example, with k equal to 2 and six retained pairs, four departures below the boundary can be absorbed before a fifth forces selection, assuming no arrivals. This reserve and its inclusive position tie-break are the most portable part of the method. A runtime with a trusted list of changed positions could also avoid comparing whole frames.

## Reuse and invalidation

A source entry holds a final value and the fields read on its last calculation. Equal values on that path reproduce every deterministic branch. Recompute on a mismatch and replace the dependencies even if the output ties its previous value. On the first revisit with pending changes, build indexes from fields to keys and keys to positions. Later revisits check only keys reached from changed fields. Repeated positions remain distinct. The post cache is independent.

Two longer frames can bypass a saved frame if they exceed capacity or are at least four times its length. These scans can use the saved records but leave their snapshots intact. Field changes accumulate across scans and empty frames. Returning to the saved frame resets the allowance. This protects a small recurring set regardless of how many intervening keys were scanned. Outside the saved frame, two queues favor reused keys and duplicates during scans. Under pressure each queue targets roughly half the slots, with priority for saved keys. Zero capacity allows only within-frame reuse.

## Costs and limits

Assume ordinary hash costs and count integer operations separately from callback costs. A different frame takes at least linear work to group and map. Account also for dependency checks, misses, queue maintenance and disposal of the previous frame. A matching tuple can still cost O(n) to compare. Index construction costs O(n plus recorded dependencies). Later updates visit the affected dependency edges, validate or refresh their keys, and process changed positions. A changed full reply costs O(n) to copy.

Sparse maintenance on d changed positions costs O(d B) worst case for list shifts, plus O(k) if rebuilding the reply. Above the larger of 1 and the smaller of floor(n/8) and floor(2n/B), select afresh in O(n log(B+1)) work. Reserve exhaustion has the same selection cost. Scans without retention select only k.

For capacity C and F fields, persistent storage is O(C + F + C F) references including dependencies, with at most C sources, C post inputs and one frame of length at most C. Temporary tables can add O(n + n F) references. Long scans discard their oversized tables. Large integers, cheap callbacks, continually changing order and broad dependencies can make bookkeeping expensive. The scan allowance can delay adoption of a larger recurring frame. All thresholds are heuristics.
