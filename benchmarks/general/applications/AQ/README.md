# Factory work order dispatch board

A workshop displays the next 16 work orders to release. Each poll
reports replacement urgency scores for orders whose records were sent
by the production system. The board must show all 16 IDs in order even
when a poll reports nothing.

## Synthetic shift

The session contains 64 to 95 lots of 32 orders each and 60 polls.
One score unit represents a quarter-hour. The score is a priority
credit minus the due slot relative to a fixed shift boundary, minus
a status penalty. Ordinary orders have zero credit and priority orders
have 32. A material hold costs 512 points. Starting an order moves it
down the board with a penalty of 1024.

Each group of 15 polls includes a supervisor expediting one order
with 96 points of credit, its subsequent start, and a clearance
message for a complete lot. A clearance message includes orders
already available. Other polls can be empty, repeat the last message
or revise a deadline. The two seeds vary the order book and updates.

## Manual implementation

`special(initial, k)` creates an independent board. Each call to
`apply(batch)` commits every replacement and returns an immutable tuple
of the first k IDs. Higher scores come first, with smaller IDs winning
ties. A batch contains at most one replacement per ID. Only the scores
and positions matter to the board. It accepts any legal score pattern.

The board stores all scores and a pool of up to k plus eight orders.
Setup selects that many leaders with a heap for a small display or a
stable full sort for a large one. The worst retained score and ID form
an inclusive cutoff. Exactly the ranks meeting that cutoff are in the
pool. The cutoff can outlive the order that originally defined it.

Each effective edit updates the full score list. If the old or new
rank qualifies, the board updates the pool against the same cutoff
throughout the batch. At the end, any pool with at least k members
contains the exact answer because every outsider ranks below every
member. An oversized pool is trimmed and its cutoff tightened. If the
pool falls below k, the board selects a new one from all current scores.
For example, a full reserve lets eight leaders fall below the cutoff
without requiring another scan of the order book.

Empty polls reuse the previous tuple. Other polls inspect each pair.
Any change to a retained rank triggers a pool sort or a fresh selection.
Storage is linear in the order count. A large promotion wave can
temporarily put the entire order book in the pool, and repeated
demotions can force repeated full selections.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
The checks compare every poll to a stable full sort and cover ties,
extreme scores, bulk changes, independent boards and saved replies.
