# Cycling team distance standings

A virtual cycling league publishes the top 25 teams by total verified
kilometres. Each scoreboard poll supplies replacement totals. A team can
lose distance when a duplicate ride is removed. Ties go to the smaller
team ID, which is the position of its initial score.

## Traffic

Each seed starts 3,000 synthetic teams with 80 kilometres plus two
independent draws from 0 through 319. The opening request has no edits.
Three rounds follow, each with 18 polls. In each round, one of the final
six polls imports event results. The participation probability for that
import ranges from 35 to 65 percent. Each participating team adds 30 to
140 kilometres. Other polls report zero to twelve distinct teams changing
by 1 to 36 kilometres. Each such change has a one in eight chance of being
a correction. Generated totals stay nonnegative.

## Online implementation

`special(initial, k)` copies the scores and uses `heapq.nlargest` over IDs
in ascending order to retain the leading group of up to twice k teams.
The second group of k provides replacements for leaders who drop out.
Each `apply(batch)` consumes one complete batch and returns an immutable
tuple of k IDs in rank order. Empty batches return the current standings.

Before a batch, the last retained team's score and ID define the boundary.
Every untracked team ranks below it. Store every changed score and add
each outside team crossing the old boundary. Comparisons use that same
boundary for the whole batch, which requires distinct IDs within a batch.
If all changes stay below it, the previous answer remains exact.

When the leading group changes, sort its candidates by ID and then stably
by descending score. If any teams remain outside the group, discard
candidates now below the old boundary. All remaining candidates outrank
every untracked team. If fewer than k remain, select again from all scores.
Otherwise retain up to twice k and publish the first k. The method accepts
signed scores and arbitrary batch order without using the traffic model.

## Costs and limits

With n teams, selection takes O(n log(k + 1)) work and the instance stores
O(n) scores plus O(k) leading IDs and reply entries. A batch of b updates
below the boundary costs O(b). Otherwise sorting m candidates costs
O(m log(m + 1)), with up to b new candidates beyond the retained group.
Making a new reply copies k IDs. A large refresh can bring almost every
team into consideration. Frequent downward corrections can force repeated
full selections.

Run `python3 -B check.py` here to compare every reply with a stable full
sort. Checks include ties at the boundary, extreme scores, complete
replacement, empty polls, interleaved instances and retained replies.
