# Choosing eight warehouse picks for expedited handling

Each release brings new single-bin order lines. A dispatcher marks the eight lines with the tightest estimated time to dispatch for an expedited crew. The rest go to the regular queue. Predictions assume a line would start under current conditions. Selecting one line does not change the estimate for another.

## Input and scoring

Each line is a nonnegative packed integer. From the least significant end the fields are packing lane (2 bits), picking zone (4 bits), piece count minus one (5 bits), and aisle depth in metres (6 bits). The remaining high bits are the dispatch cutoff in seconds from the start of the day, from 0 through 172,799. Two positions can describe identical lines. Both are eligible.

All 94 settings are supplied initially. All replacements take effect before a release. Time values are nonnegative integers up to 86,400 seconds.

* Global fields `now` and `belt` give the current time and conveyor queue delay.
* Each of 16 zones has fields `wait`, `unit`, `walk`, `limit` and `feed` suffixed by its zero-based number. They specify the wait for a picker, seconds per piece, cart time to the transfer point, maximum pieces accepted by the conveyor, and conveyor feed time. The limit is 0 through 32, with zero disabling the feed.
* Each of four lanes has fields `pack`, `cart` and `exit` suffixed by its zero-based number. These give the packing allowance, cart time from the transfer point, and conveyor exit time.

Picking costs the zone wait plus two seconds per metre for the round trip and the per-piece time for all pieces. Transfer by cart costs the two cart legs. If the line fits the conveyor, use the quicker of cart and conveyor, including feed, queue and exit. A queue delay alone at least as long as the cart trip rules out a saving.

Add picking, transfer and packing to the current time and subtract the cutoff. Round this signed lateness upward to a whole number of half minutes. A line one second late ties one thirty seconds late. Return positions in decreasing band order, with earlier positions first on ties.

## Two release patterns

Both streams have 24 releases of 144 through 240 lines. Ordinary releases are two minutes apart. Most picks concentrate in one group of four zones and use staggered lane departures over eight possible five-minute slots. A few queues and occasional conveyor limits change. During a rush, releases are thirty seconds apart, draw on all zones and target four nearly simultaneous cutoffs. All zone waits and lane allowances are refreshed after the first release. Packing deadlines then give little information for ruling out a candidate. Quantities, bin depths and destinations make most complete requests distinct even when many share the same transport calculation.

## Hand algorithm

Build 16 zone records and four lane records after each update. The cart estimate splits into a zone term, a lane term and the line's piece and depth costs. Conveyor savings split into cart time minus feed time for the zone and cart time minus exit and queue times for the lane. Subtract their sum only when positive and eligible.

Keep a heap of eight pairs of band and negated position. Once full, let q be its lowest band. A later line needs lateness strictly greater than 30q seconds to displace anyone. This also holds for negative q. Bound every finish time by the largest zone cart term at 32 pieces, plus the largest lane cart term and 126 seconds of aisle travel. If the cutoff is at least that bound minus 30q, the packed integer alone suffices to reject the line. Its cutoff occupies the high bits. Otherwise test the actual cart estimate against the same threshold before checking conveyor savings. The fastest eligible route can only lower lateness. Sorting the final heap resolves all ties.

A general runtime could share partial calculations keyed by zone and lane even when complete requests rarely recur. Keeping the changing clock outside cached travel terms would preserve those terms across releases. Moving a ranking test ahead of a branch also needs a proven bound, monotone rounding and the specified tie order. Observing a few past scores cannot establish those properties. With short lists the cost of building every zone and lane record can outweigh reuse.

Run `python3 -B check.py` for two seeds, independent arithmetic, full sorting, a hand-calculated conveyor closure, equal bands, duplicate requests at distinct positions and boundary values.
