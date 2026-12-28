# Transit ticket stock and selected route

A counter sells tickets for four routes using a common cassette of 50 blanks. At the end of each activity log the next operator needs the selected route and the remaining stock. Each log starts from its own snapshot. Return one integer per log in input order, encoded as four times the number of blanks plus the route number from 0 to 3. This gives 204 states.

| Event | Effect |
| --- | --- |
| 0 | Print one ticket if a blank remains. An empty cassette stays empty. |
| 1 | Fit a full cassette, preserving the route. |
| 2 | Hand over the counter with a fresh cassette and the default route 0. |
| 3 through 6 | Select route 0 through 3, leaving stock unchanged. |

For example, state 13 means three blanks on route 1. The commands `0, 6, 1, 0` print a ticket, select route 3, refill and print again. The result is 199 for 49 blanks on route 3. Appending `2, 5, 0, 0` leaves 48 blanks on route 2, or state 194.

## Inputs and manual calculation

Each synthetic batch has 120 independent logs of 280 to 400 actions. Most commands print tickets. Operators also select routes, replace empty or nearly empty cassettes and occasionally perform a handover. Each action has a one in a thousand chance of a handover. Only this command resets both fields.

The manual calculation strips trailing print and refill commands to find the last route selection or handover. If neither occurred, the initial route survives. For stock, find the last refill and search only after it for a later handover. Either gives 50 blanks. Without either event, use the initial stock. Subtract subsequent print requests and clamp at zero. This works even when requests continue after exhaustion.

The calculation uses the supplied bytes afresh on each call. Stripping can copy a prefix as large as the log. The method assumes that changing routes never consumes a ticket and that every successful print consumes one blank. It reports final state only.

Run `python3 -B check.py` with Python 3.10 or later to compare the manual calculation with chronological replay, including the empty batch and every sequence of zero to three events from every state.
