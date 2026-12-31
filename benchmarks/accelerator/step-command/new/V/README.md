# Copy sets for recurring project meetings

A copy shop maintains a register of A4 notices and A3 plans. One tick supplies a meeting with complete sets of the current register. The meeting then adds documents for future orders. The same three meeting types recur in order, each with its own set count and additions.

The four fields count notices, plans, total sheets printed and total cents billed. A single paid proof set opens the ledger. Each document uses one sheet. The shop charges by size plus an assembly fee per set.

Document counts grow linearly, so paper use and charges grow at most quadratically. With a constant coordinate appended, each step is the identity plus a change matrix. Changes flow from constants to document counts to totals. Any product of three change matrices vanishes, bounding even partial schedule compositions.

The model assumes fixed prices, no removed documents and enough capacity to fill every order.
