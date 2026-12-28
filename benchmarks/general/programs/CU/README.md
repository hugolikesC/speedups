# Updating many outputs that share inputs

A job contains `(operation, rows, frames)`. Each row is a fixed triple of
zero-based input indices. Each frame is a complete snapshot of the same
input slots. The answer is a tuple of frames, each containing every row's
result in its original position. Duplicate rows, repeated indices, unused
inputs and empty sequences are legal. The functions process frames in
order and keep no state between calls.

| Operation | Three inputs | Result |
| --- | --- | --- |
| `openings` | Room, staff and equipment availability as 48-bit integers | A mask of one-hour starts. Bit 0 denotes the first half hour. A start needs two consecutive free slots for all three resources. |
| `price` | Nonnegative integer cents, discount and tax in basis points | Discounted cents rounded half up, plus tax on that amount rounded half up. Rates range from 0 to 10,000. |
| `path` | Locale, section and page as ASCII slugs | `/locale/section/page.html` |

The first three workloads edit shared availability, catalogue or navigation
inputs. The fourth republishes a site with a new slug for every individual
page. Only the inputs distinguish the two path workloads.

## Example

A 10% discount on the first item changes its tax-inclusive price. The last
two rows share their inputs and keep their positions.

```python
from trial import direct, strong, optimized

rows = ((0, 2, 4), (1, 3, 4), (1, 3, 4))
frames = ((1000, 2000, 0, 500, 1000), (1000, 2000, 1000, 500, 1000))
payload = ("price", rows, frames)
expected = ((1100, 2090, 2090), (990, 2090, 2090))
assert direct(payload) == strong(payload) == optimized(payload) == expected
```

## Algorithms and costs

* `direct` evaluates every row for every frame.
* `strong` retains the preceding results. It checks each row's three
  operands in order, stopping at the first difference, and evaluates only
  rows with a changed operand.
* `optimized` identifies changed input slots once per transition. On the
  first sparse edit it builds a reverse index from each slot to the set
  of row positions that read it. The union for changed slots is exactly
  the set of rows with a changed operand. Repeated references collapse
  within a row. Distinct positions remain separate. Updates go into a
  private list that is frozen into a tuple for each new result.

Both incremental methods reuse the last answer tuple for equal frames.
The indexed method refills directly when at least a third of the inputs
change or at least half the rows are affected. These cutoffs are heuristics.
The first uses the number of operands per row. A dense edit to unused
slots can trigger unnecessary work.

With R rows and S slots, initial evaluation takes R formula calls. Index
construction takes O(S + R) space and expected work, including three set
insertions per row. A sparse update scans S slots, visits references for
changed slots and evaluates each affected row once. A changed frame still
copies R output references. Comparisons, formula costs and the size of
retained answers also matter. Large snapshots with little sharing can
make the index a loss. Changing row definitions requires a new job.

## Check

Run `python3 -B check.py` here with Python 3.10 or newer. The check compares
complete replies with an independent reference, exercises all edit subsets
on a small table and rechecks saved replies. It prints logical work derived
from the inputs and branch rules. The columns count output positions,
rows checked by the strong control, its formula calls, slots scanned by the
indexed method after the initial equality test, index insertion attempts,
indexed formula calls and full refills after the first frame. Tuple equality
and output copying are additional costs.
