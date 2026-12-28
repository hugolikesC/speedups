# Which three court handovers need attention first?

A local basketball league has three tournament desk staff checking the next round. At every refresh, each needs a pending fixture to review. The answer is the three highest priority fixture records in order. This is a review queue. Two fixtures can suggest the same spare court because staff still have to confirm a move.

Each frame contains complete tuples of active games and pending fixtures. Each active court appears once with its scheduled finish in minutes and a byte tape of plays. A fixture lists its code, scheduled tip, assigned court, optional spare and walking minutes to the spare. Every referenced court must be present. Times share one origin and each queue has at least three entries.

## From live scores to the queue

1. Each court has a document stream. Bytes `1`, `2` and `3` score the corresponding home points. Bytes `a`, `b` and `c` score one, two and three away points respectively. Other events contribute zero. Adding the two point totals component by component works at any byte split.
2. The document transformation converts the margin into a scheduling allowance. The desk reserves 12 extra minutes for a tie, six for a lead of one to three points and zero otherwise. Add the allowance and four reset minutes to the scheduled finish to get the court's estimated ready time.
3. The watched calculation reads that time and subtracts the fixture's tip time. Only a late fixture with a spare needs a second court lookup. Its alternative delay includes walking time. A later transformation scores the signed primary delay plus twice the positive delay that remains even with the better option. Without a spare, the primary is the only option.
4. The top three positions select the original fixture records. Earlier positions win ties. For example, eight minutes of delay without relief scores 24. If a spare opens soon enough for an on-time transfer, the same fixture scores eight.

The local stream follows one round through play updates, corrections, revised tip times and assignments swapped across halls. Identical tapes can reuse their scores. A score change within the same allowance band leaves the watched ready time unchanged. The turnover stream covers successive tournament rounds with fresh games and fixtures.

The direct version recounts each tape with byte counts and uses a stable sort. These short tapes and small queues make fresh evaluation inexpensive. Document comparison, tracking court reads and maintaining rankings can dominate, especially when the entire round changes. The allowances are scheduling rules for this example, with no guarantee of actual finish times.
