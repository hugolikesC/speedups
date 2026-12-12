# Morning bus bulletins

A publisher sends a complete passenger bulletin after each forecast update.
Eight eastbound routes and nine northbound routes cross at 72 stops on a
fictional grid. Each route has two more stops of its own, one at either end.
Every bulletin lists all 106 stops in name order. At a crossing, the eastbound
service appears first. A typical entry reads `E1 on time / N1 +3 min`.

## Reading the inputs

`app.case(seed)` returns `(initial, nodes, targets, names, frames)`. The 284
inputs describe upcoming trips on a single morning.

* The first 106 slots follow `names`. A slot holds a passenger notice or
  `None`. An ordinary notice follows the service text. `Stop closed` replaces
  the whole message at that stop. Buses can still pass through.
* The next 178 slots follow E1 to E8, then N1 to N9, in travel order. Each
  trip starts with a signed dispatch delay in minutes. Each later slot gives
  the change in delay over one segment. A bus running early waits for its
  scheduled departure at every stop, so negative delay resets to zero.
  A missing value (`None`) means the trip ends before this stop. It and
  all later stops on that trip show `no service` until the forecast is revised.

There are eight bulletins per morning for 14 mornings. The initial empty
edit publishes the opening plan. Subsequent edits include local advisories,
running time corrections, repeated polls and incident updates. Four mornings
have a storm alert that delays all 17 departures and cuts one trip short.
With seeds 1 and 2 those alerts change 104 to 106 stop messages apiece.
The forecast can clear again before departure. A new morning replaces the
previous plan through the same edit interface.

## Two ways to build a bulletin

The graph computes a delay and service label for each visit, then combines
labels and notices at each stop. A full traversal takes 462 node evaluations
per bulletin and 51,744 across the 112 frames. Local changes can be confined
to one stop or a suffix of a route. A later recovery may erase the effect
of an earlier delay.

`app.direct(initial, names)` builds the route layout, sorts the fixed names
once and prepares a JSON encoder. Each `apply(edits)` updates the inputs,
scans all routes once and emits a fresh list of name and message pairs as
compact ASCII JSON bytes with a trailing newline. It retains no earlier
messages. Even an unchanged forecast requires a complete document.

## Check

Run `python3 -B -bb check.py` here with Python 3.10 or newer. Only the
standard library is needed. For seeds 1 and 2 the check compares every
full traversal against the direct bytes. It also reconstructs each stop
by its grid coordinates and calculates lateness from the largest suffix
sum of the trip prefix, including the empty suffix. Each new segment adds
its change to all existing suffixes and introduces an empty one, giving
the same zero floor as waiting for the timetable.

The data are synthetic. The model covers one planned trip per route and
omits passenger transfers, congestion feedback and wall-clock progression.
The output counts describe how far edits spread. Runtime depends on the
cost of revisiting routes and serializing the complete bulletin.
