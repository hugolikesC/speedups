# Skipping repeated actions while running totals change

A warehouse starts with 120 units. Each Monday stock rises by 72 units. Over the next six days it falls by 12, 9, 14, 15, 8 and 7 units. The first week ends with 127 units. The seven closing balances sum to 1,103 unit-days. Each balance rises by seven units in week two, giving 1,152 unit-days. Doubling the first total would miss 49 unit-days.

The weekday determines the next action. When Monday returns, the loop can skip whole weeks while preserving the final state, accumulated score and any ordered output.

## What can repeat

The caller knows the number of steps in advance. A pure rule takes a control value and returns the next control, a displacement d, a weight w, a local charge c and a byte string. At position x, the action adds x times w plus c to the score, advances x by d and adds w to the total weight. For inventory, x is opening stock, d is the daily change, w is one and c equals d. Each day adds its closing balance.

The rule must depend only on the control value. A reorder triggered by low stock breaks this assumption. So do hidden mutable state, dependence on object identity and required side effects at each step. The calculation uses exact integers. Rounding during each update could change the sum.

## Discovering and applying a cycle

A dictionary records the first visit to each control. A list stores the corresponding state and output length. When a control recurs, the intervening actions form a period. The search accepts plain integer, string or bytes controls and stops on a type change.

Let one period advance position by D, add weight W and contribute score S. The next period starts D farther along, adding D times W to its contribution. For k complete periods starting at the first visit, the score increase is

S × k + D × W × k × (k − 1) / 2.

For a partial final period, retrieve the saved state at that offset. Keep its control. Increase the saved position by k times D and the saved weight by k times W. Add the position shift times the partial period’s weight to the saved score, along with the complete periods’ contribution. Use the byte counts to assemble the prefix, repeated block and final fragment in order.

## Work and limits

By default, the search covers at most 64 actions or half the run, whichever is smaller. Runs shorter than eight actions skip discovery. Every warm-up action contributes to the result. On a miss, the loop continues where it stopped. Each call drops its index. A hit saves at least half the rule calls. Hashing and arithmetic can still dominate. The entire output must be written and fit in memory.

The checks in `experiment.py` compared complete results against a direct loop calling the same rule once per action. The stock plan used seven calls and eight lookups for 3,653 days, against 3,653 direct calls. For 1,003 jobs, a scheduler made six calls and the direct loop made 1,003. Both preserved the startup label, 200 repetitions of five queue labels and two final labels while summing priority times completion time.

A cycle of 65 actions exceeded the search budget. Both methods made all 4,096 calls, and discovery added 65 dictionary entries and 64 snapshots. In another test, both paths returned 65,537 bytes. The direct loop made 129 calls and the cycle method made two. These counts describe the checked inputs. A known schedule may admit a cheaper formula.

## Other applications

The programs in `trial.py` exploit a related pattern. When an integer accumulator distributes extra actions evenly, successive gaps have at most two adjacent lengths. Euclidean division reduces the choice of longer gaps to a smaller schedule, even within an incomplete period.

A plotter emits raster moves and computes twice the signed area. A file index encodes balanced row group lengths and sums their end offsets. A camera planner marks selected frames with rotating destination IDs. Many short pen strokes test the cost of starting over for each segment.
