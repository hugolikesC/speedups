# Exact point edits with application-specific state

The movable split transfers to any associative ordered summary when edits
cluster. Its main risk is paying to repair crossed entries and then rebuilding
a tree on a scattered trace. It can also lose to a specialist when the
summary exposes more structure. This competitor keeps the edit stream online
and builds all state afresh.

* **Text.** Pack one guarded integer lane for each prefix depth, including
  the empty prefix. Subtract the current minimum from every depth. An edit
  shifts a suffix uniformly. For a positive shift, provisionally raise the
  minimum by the same amount, which lowers the other lanes instead. At most
  two unit corrections restore all guard bits. The negative minimum counts
  unmatched closes. Add the net depth to get unmatched opens. Each edit
  uses a constant number of operations on integers of O(n log n) bits.
  Their cost grows with document length.
* **Route.** Keep the endpoint and the pose just before the cursor. Walk
  between edits using forward motions or their inverses. Rotate the endpoint
  about the pivot by the change in turn, then add the difference between
  the new and rotated old displacement in the pivot frame. This uses integer
  coordinates throughout. Alternating distant edits cost O(n) each.
* **Roster.** Count every hour in parallel with binary bit planes. For
  h equal to the bit length of the row count, bias each count by
  `2**h - 2`. The top bit now means at least two and its union with parity
  means at least one. Changed hours carry or borrow together through at most
  h higher planes. Cost is independent of edit distance. This approach
  relies on small masks and reversible counts.

The strongest challenge is the roster. Its answer ignores row order, so
index distance need never enter the update. These three techniques require
different invariants. They do not replace the general associative interface.

Run `python3 -B check.py path/to/trial.py` to compare every ordered reply
and its exact types, including saved replies, mixed moves and boundary cases.
