# Scoring a repeated streak challenge

A phrase has six to nine beats, one checkpoint on beat two or three and an optional miss on the penultimate beat. Advance sums the score offsets for full phrases and the final prefix. Subtracting one per checkpoint removes the extra point already included in its offset.

The next h consecutive hits from streak s earn h(2s + h + 1)/2 bonus points. Until the first checkpoint they remain pending. Without a miss, every bonus through the last checkpoint has been posted. At most eight hits remain unpaid. Their bonuses give the pending balance directly.

After a miss, the next phrase starts with one hit and one pending point. Every later checkpoint therefore pays the same triangular number. The first payout uses the supplied streak and balance.

The solver reads at most one phrase and retains no plan. For uninterrupted runs with over three billion banked hits it uses arbitrary precision for the bonus product. The bounds assume the supplied starting ranges, awards and checkpoint positions.
