# Revising a shipping label queue

This application uses the `charge` interface of target BT. A printer
controller has a circular queue with 256 slots and keeps one slot empty
to distinguish full from empty. It can hold 255 pending jobs. Every two
minutes an order wave submits jobs, then the station services as many as
it can. Excess arrivals go elsewhere, and unused service capacity expires.
Each revised plan asks how many jobs remain at closing.

A positive rule adds jobs and a negative rule removes them. The queue
stays between 0 and 255 after **each** event. Starting at 250, a release
of 12 followed by service for 20 leaves 235 pending. Seven jobs did not
fit. The model tracks only the count, with no retries or job priorities.

Each job contains the operation tag, signed rule table, initial sequence
of rule indices, a null source and a sequence of edits. An edit replaces
one entry permanently. Its key is the opening backlog for that simulation.
Each answer starts from that key and uses all edits so far. Answers stay
in edit order.

## Traffic

Both schedules use bundles of four jobs, with larger releases for twenty
minutes of each hour. A correction changes one event by one bundle.

- The ordinary case covers four hours, or 240 events. A planner reviews
  release estimates in time order, then separately revises service capacity
  in time order. Each release has a one-in-three chance of a correction
  and each service event a one-in-five chance.
- The adverse case covers eight hours, or 480 events. Four exceptions
  arrive in shuffled order, one per two-hour interval. The cost of building
  an index is spread across only four answers.

The paired arrivals and service events, fixed opening backlog per plan
and separate review passes differ from a random walk through power settings.

## Specialist

`special` accepts any nonempty timeline in this interface. It partitions
the current events into blocks of width equal to the integer square root
of the timeline length. Each block maps an input to the input plus a
signed change, clipped to a lower and upper limit. Three integers suffice.

Build a block from the end, starting with zero change and limits 0 and
255. For a suffix with change s, the limits lie in the interval from s to
s + 255. Prepending an event d adds d to s. Clipping the event's output
before applying the suffix has no further effect because the suffix
already clips to those limits. Intersect the new attainable interval
with the limits. If it lies entirely on one side, the block always returns
the corresponding endpoint, so earlier events cannot affect it.

The call decodes the timeline and builds the summaries. When an amount
changes, the specialist rebuilds only its block. It then passes the opening
backlog through the summaries in order. No future edit is consulted.
For n events, setup and working storage are linear in n. Each edit costs
O(sqrt(n)) work, including the answer, plus one output slot. A balanced
tree can need fewer updates on long timelines. Direct replay avoids index
setup for short jobs.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or newer.
The checks compare complete replies with event-by-event replay.
