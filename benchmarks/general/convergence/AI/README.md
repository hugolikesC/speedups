# Loose stock after carton replenishment

A stationery retailer sells notebooks individually and in bundles of six.
Each carton holds 24. The packing team needs the number of loose notebooks
left after filling all orders, bringing in any extra stock in whole cartons
and setting aside complete cartons of surplus.

Let B be units on hand minus outstanding orders in units. If B is negative,
cover the shortfall by adding the smallest sufficient number of cartons.
Removing full cartons from the resulting surplus leaves exactly B modulo
24, an integer from 0 to 23. This remainder is the entire state. It cannot
tell the buyer how many cartons to order or whether there was a shortage.

## Ledger events

| Code | Event | Change to B |
|---|---|---:|
| 0 | Reserve one notebook | -1 |
| 1 | Reserve a bundle of six | -6 |
| 2 | Receive a saleable single return | +1 |
| 3 | Receive a carton | +24 |

Filling an existing reservation reduces stock and outstanding orders equally,
so shipment needs no further entry. Every transition adds its change modulo
24. A carton leaves the remainder intact. For example, start with two units,
reserve six and then one, receive a carton and accept a single return. The
balances are 2, -4, -5, 19 and 20. The final answer is 20.

## Histories and control

Each seed generates 32 independent store histories of 12 trading days.
Opening stock ranges from 0 to 60 and backorders from 0 to 30. Each day
starts with 5 to 9 carton receipts followed by 90 to 159 transactions.
The return probability is 4 percent. The bundle probability varies from
5 to 16 percent by store. The remaining orders are singles.

The manual implementation reads the changes from the transition table's
images of zero. It counts the three nonidentity event codes separately
with bytes.count, adds their weighted contributions to each opening state
and reduces once. For E total events and H histories this uses three scans
of the event bytes, O(E + H) work and constant extra state per history
apart from the output. This works for fixed additive changes and a final
remainder. It would not preserve intermediate balances or enforce stock
limits.

Every event translates the state space by a fixed amount. Two starting
states subjected to the same events retain their difference modulo 24,
so they never merge, regardless of history length.

Run `python3 -B check.py` from this directory with Python 3.10 or newer.
The checks compare chronological replay and a signed ledger against the
manual implementation for both seeds, every starting state with all event
sequences up to length four, empty input and a 65,536-event history.
