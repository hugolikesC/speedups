# Choosing library tote slots for shelving and reservations

A city library depot displays the next eight tote positions for staff to inspect. Each position serves a destination branch and collection. Several totes can serve the same destination. The display is a preview, so selecting a tote leaves the counts for every other position intact. The next refresh supplies any actual changes.

## Data and priority

There are one to seven branches numbered from zero, each with eight collections numbered from zero. A slot contains the integer `8 * branch + collection`. Each branch has 18 fields in the initial snapshot. Field order is arbitrary.

- `mode_b` is 0 for paused, 1 for reservations only or 2 for full service at branch b. The flag `closing_b` is 1 during final dispatch and 0 otherwise.
- `holds_i` counts ready reservations for destination i, from 0 through 10,000. The ordinary shelving backlog `queue_i` ranges from 0 through 100,000.

Apply all replacements before ranking. A paused branch scores zero. Otherwise, if any reservations are ready, the score is 120 plus 15 per reservation plus 30 during final dispatch. With no reservations, full service scores three points per waiting book up to 120. Reservations-only service scores zero in that case.

Round points up to a whole number of 30-point bands and cap the result at eight. Return the first eight zero-based slot positions by decreasing band, breaking ties by increasing position. Band zero supplies standby positions if needed. For example, with normal dispatch, one reservation and two reservations both land in band five. The earlier tote wins that tie even if it has fewer reservations.

## Refresh patterns

Both streams cover 36 refreshes at seven branches. On a normal run, three racks follow the same branch sequence for each collection. Each departure rotates the leading collection, changes the branches accepting totes and allows up to two destination substitutions. Between departures the display refreshes, counts change in small batches and a scan adds or removes one tote. During a return surge, two to four branches reconcile all their counters per refresh and staff scan two to four partially filled racks in new orders.

## Online selection

The specialist builds a reverse map from each field to every destination it could affect. A branch switch can affect eight codes and a counter can affect one. The map includes conditional reads even when the current mode hides them. All replacements are stored, including changes hidden by a pause or reservation. Sparse updates recompute the union of affected codes for changed values. The first frame and batches with at least half as many replacements as destination codes simply rebuild every band. This threshold is a cost heuristic.

Each code has one byte in a translation table. For ordinary shelving, rounding and capping combine to give the ceiling of the backlog divided by ten, capped at four. For positive reservation counts, start at four, add one per pair rounded up, add the closing flag and cap at eight. These integer formulas implement the same bands as the two public stages.

Keep the previous ordered reply and its eighth band. Reuse the reply when the entire slot sequence is equal and every changed band has both old and new values strictly below that cutoff. Every previous winner and every peer tied at the cutoff then keeps its band and position. No other position can reach the cutoff. Equality at the boundary matters. A queue increasing from 30 to 31 books enters band four and can displace a later tote already in that band. A change of slot order or length also forces fresh selection.

For a fresh selection, pack the current codes into bytes and translate them to bands. Search bands from eight down to zero, advancing past each match within a band. This visits matching positions in the required tie order. Stop at the eighth match. There are eight successful searches and at most eight unsuccessful searches, though a missing band can cost a full pass over the board.

## Transfer and limits

A runtime for pure scoring functions could group equal inputs, record each group's actual field reads, then update those dependencies on reevaluation. Compare the final transformed ranks against the previous cutoff after all updates. This reuse test works for any ordered rank domain with stable position ties. It needs exact sequence equality or equivalent evidence that the positions are unchanged. It assumes no periodicity.

The byte representation additionally needs compact input codes and few rank levels. Large sparse alphabets can make table construction wasteful. Equality checks can scan the entire input, and fresh selection allocates packed and translated copies. Even an absent destination can conservatively trigger a rerank here.

Run `python3 -B check.py` to compare complete replies with independent sorting from fresh scores. The checks include changed read paths, repeated destinations at distinct positions, a cutoff tie, boards of 8 and 2,048 slots, and prefix replay. For each of seeds 1 and 2, 24 of 35 ordinary transitions retained the slot sequence and 22 satisfied the full reuse test. Neither surge stream retained a sequence across consecutive frames. These counts describe the checked inputs only.
