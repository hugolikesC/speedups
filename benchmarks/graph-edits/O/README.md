# Sensor dashboards after edits

`workload.cases(seed)` builds two synthetic telemetry streams. Each case
returns the initial inputs, the graph in dependency order, the ordered target
indices and a list of edits. The first empty edit requests the initial display.
The graphs and updates use integer arithmetic and private random generators.

| Case | Inputs | Nodes | Targets | Frames | Calls in a full replay |
| --- | ---: | ---: | ---: | ---: | ---: |
| `o-room-comfort` | 200 | 356 | 100 | 96 | 34,176 |
| `o-solar-output` | 120 | 582 | 78 | 96 | 55,872 |

## Room comfort

Eight floors each have eight meeting rooms. The inputs start with eight
floor setpoints, then one temperature, relative humidity and occupancy flag
per room. Temperatures use tenths of a degree Celsius, humidity uses whole
percent and occupancy is zero or one. An event edits at most two fields.
The stream includes small sensor changes, occupancy changes, setpoint
adjustments, sensor outages, reconnection, retransmission and quiet intervals.

The first four targets give occupied, flagged and offline room counts and a
notice for the building. Next come the same four fields per floor, then all
64 room labels. A missing reading takes precedence over vacancy. In an
occupied reporting room, a temperature more than 1.5 °C from the floor
setpoint takes priority over humidity outside 35–60 percent. Each flagged
room counts once. The comfort notice requires at least two flagged rooms
and at least a third of occupied rooms. An offline sensor independently adds
a sensor notice. The four possible outcomes are `comfort`, `sensors`, `both`
and `None`.

## Solar output

Twelve zones each submit irradiance, module temperature and eight power
readings per upload. The stream includes moving cloud, shade, a reported
zero, a zone outage and a repeated upload. All 120 fields are supplied
after the initial display.

For a synthetic 5 kW string, let G be irradiance in W/m² and T the module
temperature in tenths of a degree Celsius. Reference watts are
`G * (1000000 - 350 * (T - 250)) / 200000`, rounded to the nearest integer
with ties up. Missing meters contribute neither output nor reference watts.
A zero reading counts as a report.

The fleet summary comes first, then the twelve zone summaries. Each has six
fields in order. They are reporting count, measured watts, matched reference
watts, low-output count, total positive shortfall in watts and the ratio of
total measured to total reference watts in thousandths, rounded down.
Low output means strictly below 80 percent at a reference of at least 1,000 W.
The ratio is `None` when no meters report or average reference power is
under 1,000 W. Excess generation cannot cancel another meter's shortfall.

## Checks and scope

```sh
python3 -B -bb check.py
```

For seeds 1 and 2 the checker validates graph order, reachability, scalar
types and ranges. It replays each graph twice and compares every target with
an independent calculation. Extra checks cover threshold equality, missing
readings and zeros. All inputs and nodes reach a target.

Across the 95 transitions for seeds 1 and 2 respectively, the room display
stayed unchanged 57 and 55 times, with 100 effective field changes per
stream. The solar display repeated once in each stream, with 11,189 and
11,182 effective field changes. These counts describe the data only.

The settings are illustrative. These graphs do not implement control actions,
historical alarm persistence or physical calibration.
