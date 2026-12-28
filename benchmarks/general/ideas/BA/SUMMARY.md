# Sharing failed checks across rules with bounded speculation

Two subscriptions require a delivery address. One also checks package weight. The other checks the route and carrier before looking for the address. If the first subscription finds no address, the second can reject the shipment without checking the route or carrier. If the next shipment also lacks an address, testing that field first may save the same work.

## What can be shared

Each rule is a fixed ordered list of distinct checks. It passes if all its checks pass. An empty rule passes. Batches can vary in size. Each reply preserves request order and gives one Boolean per rule, including duplicates.

Each check ID identifies one operation and its arguments across all rules. Checks run sequentially on immutable input, always return a Boolean and have no side effects. Results must be deterministic but can be correlated. Reordering is unsafe if callers observe exceptions, callback order or which check failed first.

## How the evaluator learns

In `experiment.py`, each rule has a bit mask of required checks and one initially empty hint. Two more masks record passes and failures on the current input. Any required bit in the failure mask rejects the rule. All required bits in the pass mask confirm it. Otherwise the evaluator follows the original order, skipping known passes. Each distinct check runs at most once per input.

A rule can remember a failed check even when another rule discovered it. On a new input, both result masks start empty. A hint only changes the test order. When the next ordinary check is unknown, the evaluator may probe a different untested check suggested by the hint. If it fails, the rule is settled. If it passes, the evaluator clears the hint and resumes the scan.

A rule visit permits at most one probe. By default, four new ordinary calls must separate probes across all requests on one input. A successful prediction resets the wait at the next input. A miss carries over any remaining wait.

## A bound and its limits

For any prefix of requests on one input, let B count calls made in the original order with shared memoization and short-circuit evaluation. Every ordinary call in the new scan belongs to that baseline because all earlier checks in its rule passed. Just before a probe, the pending ordinary check also belongs to the baseline and has yet to run. B is at least one for the first probe and must cover four more distinct ordinary calls per additional probe. The total is at most B plus one quarter of B rounded up.

One costly probe can outweigh many cheap checks. Turning off probes retains the shared masks and limits calls to B. Sparse IDs make masks wide, so include the cost of renumbering them. Building masks visits each rule entry. Each fresh result sets a bit, and each mask operation can touch every word of the mask.

## Observed work

In a synthetic test, 56 detailed subscriptions each needed seven of eight fields. Two fields were missing for runs of eight inputs. Eight status subscriptions used separate checks. Across 128 inputs and 12,800 answers, including warm-up, ordinary memoization used 9,520 calls. Trying each rule's last failure first with memoization used 1,865. The shared masks with paced probes used 1,381. This required compiling 864 entries into 64 masks, making 15,856 result lookups and writing hints 11,589 times.

In a second test, the checks in each disjoint pair took turns failing. Across 32 inputs and 3,200 answers, paced probes used 3,328 calls against 3,072 for ordinary memoization.

## Applying the idea

The batch variant in `trial.py` maps each check to its users, skips checks with no surviving users and moves effective failures forward for the next record. It routes workshop reports to saved phrase searches, compares kit requirements with warehouse stock and checks itineraries against appointment times. An adverse inventory case keeps almost every bin stocked, leaving few opportunities to eliminate rules early.
