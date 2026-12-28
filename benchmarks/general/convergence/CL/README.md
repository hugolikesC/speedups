# Product stock and backorders

A shop rebuilds two dashboard counts for each product from a mixed event
log. The pick shelf holds up to 15 units and the local desk tracks up to
15 open backorders. Extra stock goes to reserve and additional orders go
to a central desk. Decrements stop at zero.

The warehouse posts physical movements and the order desk posts changes
to open orders. A delivery can sit on the shelf while a customer order
awaits dispatch. Filling an order requires separate stock and order
postings. Neither count automatically changes the other.

## Event rules

The state is 16 times the shelf count plus the open order count. Each
history supplies an initial state and a byte string in chronological order.
Its answer is the final state. The batch returns one integer per history
in input order.

| Code | Effect |
|---|---|
| 0, 1 | Pick one or two units, respectively |
| 2, 3 | Return one unit or receive a carton of four |
| 4, 5 | Open or close one backorder |
| 6 through 21 | Set shelf count to the code minus 6 |
| 22 through 37 | Set open orders to the code minus 22 |

For example, state 66 means four units and two orders. Events
0, 4, 11, 3, 5 pick one unit, open an order, count five units on the
shelf, receive four units and close one order. The final counts are
nine and two, so the answer is 146. The shelf count preserves the
order opened before it.

## Synthetic histories

Each seed generates 48 product histories of 44 to 70 days, with 16 to
28 movements per day. A third of days are delivery days in expectation.
The weights for codes 0 through 5 are 51, 7, 5, 9, 17, 11 on sales days
and 34, 4, 8, 22, 10, 22 on delivery days. Shelf counts and order reports
arrive independently at day end with probabilities 1/7 and 1/10.
Reported shelf counts are uniform from 0 to 15. Order reports use the
smaller of two such draws to favor shorter queues.

## Manual replay

Updates to different counts commute. Within one count, only its last
absolute report and subsequent movements matter. No event overwrites
the entire state. For each feed the specialist uses byte stripping to
locate the last report, then byte deletion to isolate the remaining
movements. If there is no report it processes that feed from the start.
It applies the supplied table in order within each feed. All setup and
filtering occur inside the call.

Work is linear in the number of histories plus total event bytes in the
worst case. Temporary byte strings can occupy space proportional to the
longest history. Short logs or missing reports may leave little work to
skip. The split would be invalid if, for example, accepting an order
depended on current shelf stock. It also does not reconstruct intermediate
dashboard states.

Run `python3 -B check.py` on Python 3.10 or later for both seeds, complete
single-transition checks, chronological replay and boundary cases.
