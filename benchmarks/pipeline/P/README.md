# A day of charging across eight depots

A fleet planner needs a new cost report after each revision to tomorrow's
schedule. A vehicle group moving by an hour changes two inputs. Replacing
the whole forecast can change hundreds. Every request returns the complete
report, including when the numbers stay the same.

Run `python3 -B check.py` with Python 3.10 or later. The application uses
only the standard library.

```python
from app import case, direct

initial, nodes, targets, names, frames = case(1)
report = direct(initial, names)
for edits in frames:
    wire = report.apply(edits)
```

## Model

Each depot pools charging requests. At the start of an hour, new requests
join any unfinished work. The depot delivers as much as it can within its
charger rating and the feeder capacity left after building load and solar
generation. Unfinished requests carry forward. Solar surplus is curtailed.
The units are integer kWh over one-hour intervals, so average kW has the same
numerical value. The forecast assumes no losses or departure deadlines.

Energy charges cover **all** metered imports at the shared hourly price in
cents per kWh. Each depot pays an additional demand charge only for the
increase above its existing monthly peak, at its own rate in cents per kW.
The fleet cost adds the eight bills. Fleet peak demand takes the maximum
of the simultaneous hourly totals. The depots have separate meters and
contracts. Prices affect the bill, while charging always runs as soon as
capacity permits.

The first 24 inputs are prices. Each 77-slot depot block holds starting
backlog, feeder and charger limits, historical peak and demand rate, then
24 hours each of building load, solar output and incoming requests.
Each depot and the fleet report delivered and pending energy, imports,
curtailment, peak demand, both charges and their sum. Another 24 rows give
fleet imports by hour.

## Revisions and checks

Twelve alternatives cover the same day. Each starts with a forecast and
includes two changes to arrival times, a temporary reduction in a depot's
charger rating and its reversal, plus revised prices, carry-in and sunlight.
The first frame requests the initial result. Later edits replace only
changed slots.

| Seed | Updates changing 1–2 inputs | Price or solar revisions | Full forecast replacements | Empty updates | Unchanged reports | Total bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 59 | 24 | 11 | 1 | 12 | 275,224 |
| 2 | 60 | 24 | 11 | 0 | 7 | 275,375 |

Update counts exclude the initial frame. Bytes include all 96 responses.
The graph has 640 inputs, 1,624 computations and 96 targets. Full traversal
requires 155,904 calls. The direct implementation pre-sorts the fixed names,
then recomputes all 192 depot-hours and writes fresh compact ASCII JSON
with a final newline on each request.

The checker compares every byte against a full traversal. It independently
checks cumulative charging and energy balances, retains earlier reports,
and tests staggered peaks, disabled chargers, restoration and escaped labels.
These are synthetic workloads. The counts do not measure running time.
