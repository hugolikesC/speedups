# Two transport networks after edits

`workload.cases(seed)` builds two fictional networks. Each case supplies an initial input tuple, callbacks and their parent indices, ordered targets and a list of input edits. The first frame has no edits. Every input and computation lies on a path to at least one target. A closed connection or an unreachable destination has value `None`.

| Case | Inputs | Computations | Targets | Frames | Calls in a full replay |
|---|---:|---:|---:|---:|---:|
| `m-transfer-forecasts` | 111 | 429 | 21 | 82 | 35,178 |
| `m-hub-traffic` | 202 | 696 | 18 | 72 | 50,112 |

## Morning transfer forecasts

A journey planner considers three start times at one origin. Each of six successive districts has seven stops. Services connect nearby lanes, with a few express links across two districts. Each link has a transfer allowance, a repeating departure pattern and an adjustable ride duration. Arriving earlier cannot make an onward connection worse, since waiting is allowed. The planner keeps the earliest arrival at each stop.

The first seven outputs give terminal arrival minutes after midnight for a 7 am start. The next two groups start at 7:30 am and 8 am. Most updates replace one ride estimate. Three temporary stop suspensions remove and later restore all incoming services. There are also unchanged reports. Service repeats throughout the planning horizon, without capacity limits or a last departure.

## Inbound road traffic

Nine origins feed a hub through eight successive belts of junctions. A road's estimated time in seconds rounds its driving time up and adds signal delay. Starting at the hub, the computation finds the shortest remaining travel time at each junction. Both fleets use the same road estimates. The first nine targets permit tolled bypasses and the last nine prohibit them. The objective is travel time alone.

A five-minute traffic feed moves the morning peak inward. Reports include common local disturbances and individual speed changes. One entrance loses its ordinary roads for four reports while its bypass stays open. Each calculation holds the current speeds fixed for a whole journey. Neither network allows backtracking.

## Reproduce

Use Python 3.10 or newer with the standard library.

~~~sh
python3 -B -bb check.py
~~~

The checks replay both seeds and compare every target with an independent calculation using the same raw links. The transit check scans explicit departures chronologically. The road check runs forward Dijkstra searches tracking whether a bypass was used.

Across seeds 1 and 2, the transit feed changed zero to four inputs per update. Its output tuple changed on 18 and 13 of 81 updates respectively. The road feed changed 153 to 195 inputs per update and its output tuple changed on all 71 updates in both runs. These counts describe the workloads.
