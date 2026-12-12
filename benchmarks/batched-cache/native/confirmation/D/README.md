# Public transit map views

Run `python3 -B check.py` in this folder with Python 3.10 or newer.
The two streams from `cases(seed)` use only invented records and the
standard library. The check expands the full service day for each queried
stop and decodes route numbers independently for seeds 325741 and 918353.

## d-stop-boards

A rider selects a time, then pans a map one block per view. Five sessions
show ten views each. A view lists four rows of five stops from north to
south and west to east. Nearby views ask about many of the same stops
using freshly formatted IDs. There are 1,000 requests.

The map is a grid with 12 rows and 18 columns. Each row has a line and
every third column has a crossing line. Vehicles run both ways at fixed
intervals. First trips leave the west and north ends at 05:00 and the
opposite ends at 05:05. No trip starts after 23:00. Vehicles take two
minutes per horizontal hop and three per vertical hop.

An ID such as `1@312` means stop 1 at minute 312 after midnight. Stop
numbers start at zero and run across rows. The evaluator combines up to
four directions and formats the next three departures, including the
selected minute. Ties use the line and direction code. Terminal arrivals
are excluded. An empty board returns `None`.

## d-route-directory

A separate regional map exports a directory in district and route order.
Each of 12 districts has 45 to 63 active routes. Route numbers encode
ordered pairs of nine local landmarks. Each page holds up to 20 routes
within one district. Every ID occurs once. The inexpensive query looks up
two endpoints and formats a label such as `R01-01 Arcade to Bridge`.

## Scope

Untimed setup builds the service intervals, read-only endpoint records
and request lists. The seed selects map paths and active route numbers.
The data stays fixed during a run. The examples omit live delays, service
exceptions, overnight trips, transfers and map rendering.
