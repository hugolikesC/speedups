# Planning tote movements on a factory cart

This application uses the CE trial's `transcript` operation. One cart follows
a published schedule through a factory. Each row gives the station code and
arrival time in seconds from shift start. A request gives the first eligible
call number, counted from zero, and the required stations in order.

Choose the earliest eligible visit for each station, advancing at least one
call after each match. For example, given visits to station 3 at 10 seconds,
station 5 at 20 and station 3 at 30, the route 3 then 5 returns (10, 20)
from call zero. From call one it returns an empty tuple because no visit to
5 follows the later pickup. No partial times are returned.

Questions are independent feasibility checks. They do not consume cart
capacity. Stop times allow for loading and unloading. A tote can stay on
board for later circuits but cannot travel beyond this shift.

## Traffic

Both cases share a schedule of 52 circuits, each with 24 regular calls and
one of four rotating sidings. Two staffed rounds add a container exchange,
giving 1,302 calls. The seed changes station codes, travel times, staffed
rounds and requests.

* Ordinary dispatch asks 64 pickup and delivery questions. Each pickup is
  at a regular stop. The destination can also be a siding.
* The adverse batch asks about ten damaged totes. Each must visit the
  exchange between pickup and delivery. A request can require a long
  search or miss the last exchange entirely.

Unlike the original word searches near the beginning of a transcript,
release points range across the shift. The order of calls is cyclic and
stops have different service frequencies. The small exception batch gives
any index few requests over which to recover its construction cost.

## Application-specific control

Station codes fit in one byte. Each call to `special` extracts the codes
into a fresh byte string and uses its built-in forward search from each
required offset. Only matched positions access the timestamp column.
Textual or wider integer keys fall back to a tuple of exact keys. Queries
are processed in order without inspecting later requests.

For N calls, Q requests and D positions searched, work is O(N + Q + D)
for fixed-size keys, plus output construction. The extracted column uses
O(N) space. Each request advances monotonically, but separate requests can
scan the same long stretch again. A very short batch can also leave most
of the extracted column unused.

Run `python3 -B check.py /path/to/trial.py` with the inspected CE trial
on Python 3.10 or newer. The check compares complete ordered replies with
an independent subsequence matcher, including boundary and missing stops.
