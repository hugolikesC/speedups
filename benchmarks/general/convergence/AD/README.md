# Pending priority callbacks

A customer service desk reserves 12 waiting places for priority callbacks.
Each history gives the opening queue length and a chronological event log.
The answer is the number still waiting after the last event. The result
tuple follows the input order.

* Event 0 requests a place. At capacity, the request goes to ordinary
  scheduling and the priority queue stays full.
* Event 1 is an opportunity to assign one callback to an available agent.
  If the queue is empty the agent takes other work.

The log records opportunities even when a callback cannot be assigned.
Every event is therefore valid at every occupancy. Neither event resets
the queue. Starting at 11, two requests followed by one opening produce
12, 12 and finally 11.

## Inputs

Each seed creates 20 independent desk histories with starting counts
drawn uniformly from 0 through 12. In each of 40 service hours the
generator draws a volume of 64 to 120 events and a request probability
from 42% through 58% in one-point increments. Events use that hour's
probability independently. The queue carries over between hours. Only
the starting count and event bytes reach the solver.

## Manual solution

The two transition rows describe unit steps clipped to the range 0 to
12. The solver reads their signed changes at occupancy one. For fewer
than 12 events it walks the table forward.

For longer logs, read backward and add the signed steps. Let D be the
current sum and L and H the smallest and largest sums seen, including
zero. The suffix already read maps an incoming count x to x + D clipped
to the interval from H through 12 + L.

Initially that interval covers all counts. Prepending a request adds one
to D and can raise the lower endpoint to the new D. Prepending an opening
subtracts one from D and can lower the upper endpoint to 12 plus the new
D. These are exactly the updates to H and 12 + L. Unit steps ensure the
endpoints meet before they can cross. Once H minus L reaches 12, the
suffix yields H for every possible earlier state, so the solver stops.

Twelve requests followed by four openings leave eight waiting regardless
of the prefix. Alternating requests and openings can preserve different
starting counts for the entire history. Work is linear in the number of
events examined plus the number of histories, with constant working
space outside the answers. Only final counts are available. Tracking
waiting times or individual assignments would require more state.

Run `python3 -B check.py` with Python 3.10 or later. It checks both seeds,
every single transition, empty inputs, saturation in both directions,
alternation and saved results against chronological replay.
