# Equipment rental staging list

A warehouse fills a cart for the next 32 rental pickups that need preparation.
Each reservation keeps its original zero-based ID. Its priority is the number
of half-hour slots needed for preparation minus the scheduled pickup slot.
A pickup in slot 6 that needs three slots of preparation scores −3. It comes
ahead of a pickup in slot 5 that needs only one slot and scores −4.
Equal scores go to smaller IDs first.

## Generated input

`cases(seed)` supplies 2,400 synthetic reservations over ten working days of
16 slots each, with a fixed time origin. Preparation takes one to four slots.
A held reservation gets −1000, below every active score in the example.
Held records remain in the ranking and can be rescheduled.

The initial refresh has no edits. The next 47 refreshes each contain zero to
three distinct reservation IDs and their replacement scores. The desk can put
a reservation on hold, move pickup into the first two hours or rebook it
anywhere in the schedule. The input carries only scores and edits.

## Manual implementation

`special(initial, k)` groups IDs by score in one pass. IDs arrive in ascending
order, so only the distinct scores need sorting at setup. Each call to
`apply(batch)` processes one complete batch and returns a tuple of the first
`k` IDs. The board keeps no future changes.

For a small edit the board uses binary search to move an ID between ordered
groups. It inserts or removes score levels when groups appear or disappear.
It then reads the highest scores first, taking the lowest IDs from each group.
If every changed ID stayed strictly below the old cutoff score, the previous
reply is still correct. The edits are kept for later refreshes. A change at
the cutoff triggers a fresh reply because a lower ID can win a tied place.

The board accepts arbitrary integer scores within the input contract. Lists
can shift many entries on insertion or removal, especially in a large tie.
A batch that replaces at least half the scores triggers a full regrouping.
This threshold is a heuristic. Each board stores all IDs and scores.

Run `python3 -B check.py` on Python 3.10 or later to compare every reply with
a stable full sort. Checks cover both seeds, independent boards, retained
replies, empty batches, tied priorities, extreme scores and bulk changes.
