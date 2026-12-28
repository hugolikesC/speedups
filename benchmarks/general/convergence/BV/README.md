# Customer support callbacks awaiting assignment

Each shift begins with 0 to 200 unassigned callback requests. Intake adds requests up to the desk limit of 200. Overflow goes to another desk and never returns during this shift. Agents claim up to the available number of requests. Unused claim capacity expires. The answer is the closing queue size for each independent shift in input order.

For a batch size k from 1 to 12, event code k − 1 means intake and code 12 + k − 1 means a claim. Each of the 24 table rows maps all 201 possible counts. No single event resets the queue.

For example, a desk opens with 197 requests. Seven arrive, so the desk takes three and diverts four. Agents then claim twelve and two more arrive. The codes (6, 23, 1) leave 190 requests waiting.

## Traffic

Each seed generates 72 histories with distinct starting counts, including 0, 1, 2, 198, 199 and 200. The others are sampled without replacement. Each shift contains 600 to 1,500 events. Every 24 to 160 events the intake probability is drawn again between 20% and 80%, with the final stretch truncated at shift end. Each event is a single request with probability 3/4. Otherwise its size is uniform from 2 to 12. Events describe offered work and claim attempts, so they remain valid for any initial count.

## Manual solution

Let C be the capacity. Each event adds its signed change, then clips the count between zero and C. For a transition row f, its change is f(0) + f(C) − C. The specialist recovers these changes once per call. Histories too short to span the capacity even at the largest batch size use forward table lookups.

For longer histories, scan backward. Track the sum s of changes seen so far and the largest and smallest sums H and L reached, including zero. While H < C + L, applying the scanned suffix to a count x gives x + s clipped to the interval from H to C + L.

To see why, prepend an event of change d. Clipping x + d to the queue limits and adding s gives x + d + s clipped between s and C + s. The existing output interval lies inside those limits, so clipping to the existing interval alone suffices. The new sum is s + d. If it reaches the old upper bound, every input ends at that bound. If the new sum plus C falls to the old lower bound, every input ends at the lower bound. Otherwise the two running extremes tighten the interval.

A fixed answer makes earlier events irrelevant. Alternating intake and claims may require reading the entire history. Work is linear in the table's row count, number of shifts and events examined. Temporary storage holds one change per event code and a few counters. The shortcut assumes clipped additions and final counts only. It does not recover diverted volume or apply to arbitrary transition tables.

Run `python3 -B check.py` with Python 3.10 or later for independent forward replay, transition and boundary checks.
