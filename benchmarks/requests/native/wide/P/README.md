# Transit board

`workload.cases(seed)["transit-board"]` returns the initial inputs, question
count, computation and pages for a synthetic morning bus service. A dispatcher
reviews 32 lines with 16 upcoming trips per line. Each trip has an origin
and 12 downstream timing points. Times are integer seconds from midnight.
Link estimates include dwell. Vehicles wait at timing points if early.

Each screen shows two lines, eight departures per line and four stops at a
time. The user scrolls to the middle of the route, refreshes there and
continues to the terminus. A pinned trip shows all stops, repeating some
questions from the grid. Three adjacent entries get rapid link revisions.
Dispatch also revises origin times, suspends or restores individual trips
and occasionally sends a line around stop 6. Both time bands revisit the same
lines, so an earlier change can matter after a long absence.

## Layout

Line and trip numbers start at zero. Trip `t` belongs to line `t // 16`.

* Input slots `2*r` and `2*r+1` hold line `r`'s diversion flag (0 or 1) and
  bypass duration. Each trip's 25 inputs start at `64 + 25*t`. They give
  the predicted origin departure or `None` for a suspended trip, 12 booked
  departures and 12 link durations.
* Question `r` gives the active bypass duration or `None` for normal service.
  Each trip's 25 answers start at `32 + 25*t`. They give the origin forecast,
  12 departure forecasts and 12 delays. The departure at each stop is the
  later of the booked time and the previous departure plus travel. Delay
  is departure minus booked time. During a diversion, stop 7 depends on
  stop 5 directly. Omitted stops and suspended trips return `None`.

## Direct alternative and checks

`special(initial, count, compute)` builds a flat answer table up front. On
each page it applies all edits, resolves line changes and refreshes each
affected trip once in a forward pass. A changed active bypass affects all
16 trips on its line. Revisions to an inactive bypass stay in the input
table until needed. Ordered lookups use `operator.itemgetter` for multiple
requests. This design pays for all 512 trips at setup and assumes the fixed
timetable layout and independent vehicles.

Run `python3 -B check.py` on Python 3.10 or later. It compares with a fresh
recursive memo per page, tests hidden edits and empty pages, and revisits
every question in reverse order. Both seeds visit all 12,832 questions
and read 12,697 of 12,864 inputs across 128 pages with 19,840 requests.
Seed 1 reaches 28,326 distinct question and page pairs and seed 2 reaches
28,325. Maximum call depth is 14. These figures describe synthetic coverage.
