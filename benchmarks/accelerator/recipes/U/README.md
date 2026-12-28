# Which four workshop kits should be staged first?

A community workshop is planning a day of tool bookings. After each batch of revisions the desk needs four cards, each giving a booking position and the latest minute to start gathering its materials. Minutes are relative to opening, so a negative value flags advance preparation. Earlier deadlines take priority. Smaller positions break ties. The board suggests an order of attention without allocating staff or reserving stock.

## Requests and estimates

The initial board contains each position from zero through the board size minus one exactly once, with at least four positions. Each subsequent batch replaces zero or more whole records, at most once per position. A record gives the position, station, booked start minute and a nonempty tuple of material requests. Each request gives a positive aisle number, bay number and quantity for one distinct bin.

A picker walks down the main corridor as far as the last required aisle and back. Each visited aisle needs one return trip to its farthest required bay. The estimate allows 16 seconds per corridor interval and 6 per bay including the return, plus 15 seconds per bin and 4 per unit. Round the whole pick up to complete minutes. Stations 0–2 are presses, 3–5 plotters, 6–8 looms and 9–11 sewing machines. Their setup allowances are 3, 4, 6 and 5 minutes respectively. Subtract picking and setup from the booking minute to obtain the deadline.

## Combining the operations

The map key is the ordered tuple of bin requests. Its callback computes only picking time, so equal keys always give equal results. Two bookings can share that calculation and still have different deadlines. The program combines each mapped duration with the booking's own station and start, then sends the negative deadline to the ranking index at the original position. It initializes the index from the full board and submits absolute replacements for each batch. Equal scores and identical kits keep separate positions. A local score list supplies the displayed minutes.

The ordinary Python version caches picking times for one board, edits the scores in place and uses a stable sort of position IDs after each batch. The class stream reuses standard project kits across small revisions. The open workshop stream changes more bookings and uses custom material lists. Hashing nested requests, managing the cache and rebuilding the ranking after broad changes can dominate the short picking calculation. The explicit ranking index remains active even when the map runs in direct mode.
