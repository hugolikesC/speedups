# Supermarket drinks case replenishment

A supermarket chain collects two running counters for each drink at each
store. One counts units supplied, including opening stock. The other counts
individual units sold. A stockroom preview reports how many sealed cases
of twelve would cover the gap until the next delivery. Extra units stay
in the stockroom. A preview never changes either counter.

## Reading a report

Each item is an integer with four unsigned fields. From the least significant
bit upward these are units sold (16 bits), units supplied (16), product code
(5) and delivery route (5). Sales cannot exceed supply. The store routes
the reply by its position in the input. Reports can repeat and their order
matters. The calculation requires no store identifier.

Each referenced product has fields `plan_p`, `reserve_p` and `rate_p`.
Each referenced route has `minutes_r` and `traffic_r`. Substitute the
decimal code without leading zeros for p or r. Codes can be sparse. The
initial table contains at most 128 fields. Values range from 0 through
65,535, with −1 also allowed for a plan. A frame replaces all of its
specified values before calculating any replies.

* A plan of −1 pauses replenishment and sets the target to zero.
* A positive plan sets an absolute target in units, for example for a
  fixed display.
* A zero plan uses the reserve plus projected sales. Multiply the normal
  daily sales rate by the minutes of cover and the traffic percentage.
  Divide by 144,000 and round up to a whole unit. Zero minutes or a
  zero rate leaves just the reserve.

The score is the target minus units on hand. A nonpositive score gives
zero cases. Otherwise divide by twelve and round up. For example, a daily
rate of 120 for 120 minutes at 100 percent projects 10 units. With a
reserve of 5 the target is 15. Three units on hand require one case,
while two require two cases.

## Repeated calculations inside distinct readings

The specialist separates the target from the two counters. Each product
supplies a base and a rate. In automatic mode these are the reserve and
daily rate. Fixed and paused products have zero rate and their selected
target as the base. Each route supplies the product of minutes and traffic.
These three quantities determine the target completely.

The upper ten bits of a report select a slot in a 32 by 32 table of
targets. Initially all slots are empty. A change in a product's effective
base or rate clears its column. A change in a route's minutes times traffic
clears its row. The specialist records raw changes even when their current
effect is zero. For example, a rate edit during a fixed display becomes
visible when automatic replenishment resumes. A retained target is valid
because its three inputs have stayed equal. The first request after
invalidation rebuilds it. Counter subtraction and case rounding still run
for every position. All state is local to one stream.

A general runtime could separate a pure calculation at the point where
two computations meet. Here one branch uses only the product and route
plus changing fields. The other uses only the counters. Caching the first
branch by its smaller input and tracking its field dependencies permits
reuse even when the full item has never appeared before. A change to
traffic need not invalidate a fixed display if the runtime tracks which
fields the branch actually read. The specialist conservatively clears the
whole route in that case.

## Traffic and limits

Both streams follow 18 stores, 12 drinks and 24 reporting rounds. Each
round includes 16 to 18 stores with occasional retransmissions. Sales
advance the individual counters. Simulated restocking adds whole cases
independently of the previews.

Ordinary service groups six stores per route and makes occasional forecast
or policy corrections. On a busy day each store has a separate delivery
window. Almost every window is revised between rounds and some sales
rates also change. In this case a product and route pair often appears
only once before its target is invalidated. Grouping then adds bookkeeping
with little reuse. The fixed table also depends on the small code spaces.

Run `check.py` with assertions enabled. It checks both streams at seeds
1 and 2, direct field reads, independent quotient and remainder arithmetic,
a hand-calculated series and a full 128-field configuration. It repeats
the checks with reversed field and report orders and verifies saved replies.
