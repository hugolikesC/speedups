# Environmental alarm board

A storage facility polls 120 probes in 12 rooms. Operators want a complete
snapshot of exceptions after each update. Many readings move within their
bands, so a large input update can leave every displayed field unchanged.
Changing one humidity limit can alert two probes without a new reading.

Run `python3 -B check.py` here or pass the path to `check.py` from another
directory. The scripts use the Python 3.10+ standard library.

## Board rules

Each room occupies 24 input slots. Four inclusive limits hold the low and high
temperature and then the low and high relative humidity. Ten pairs of current
readings follow in the same order. Units are tenths of a degree Celsius and
tenths of a percentage point. An omitted slot keeps its last value. An explicit
`None` marks one channel unavailable. All edits in a frame take effect together.

A quiet probe displays JSON `null`. Other probes show `cold`, `hot` or `T?` for
temperature and `dry`, `damp` or `RH?` for humidity. Two faults share a label
such as `hot/RH?`. Each room reports affected probes, missing channels and a
state. A room with every channel missing is `offline`. Two or more probes
reporting the same excursion trigger `alarm`. Opposite excursions and missing
readings never form that quorum. Any remaining fault gives `watch`, otherwise
the room is `clear`. Five site totals count affected probes, missing channels
and rooms in each of the three exceptional states.

## Edit history

The synthetic two-hour trace begins with a full board. Each minute two probes
per room report in rotation, with a full refresh every 20 minutes. A door
warms one area, one humidity channel drops out and a vent cools and dries
another area. Two extra frames after minutes 45 and 75 tighten and restore a
humidity ceiling near a damp wall. At minute 61 a different room's gateway
explicitly marks every channel missing. It reconnects at minute 70.

The seed varies room assignments, setpoints, probe offsets and noise. Event
times stay fixed. The rules use current reports only, with no inferred timeouts,
hysteresis or history of acknowledgements. These are illustrative settings.

| Seed | Slot writes | Value changes | Board changes | Field changes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 6,914 | 5,901 | 21 | 113 |
| 2 | 6,914 | 5,882 | 21 | 113 |

Each of the 122 updates after initialization changed an input. For each seed,
101 updates preserved the entire board and only 113 of 19,642 field comparisons
differed. This describes output stability. The cost of processing the edits,
checking the limits and returning the full JSON still matters.

## Reproduction

```python
from app import case, direct

initial, nodes, targets, names, frames = case(1)
board = direct(initial, names)
snapshots = [board.apply(edits) for edits in frames]
```

The graph has 288 inputs, 401 calculation nodes and 161 named outputs. A full
traversal on all 123 frames evaluates 49,323 nodes. The direct implementation
scans every probe with a fast path for two in-band readings. Omitting these
pairs from the fault tally preserves every count. It checks the fixed name
order once and rebuilds the sorted array of name and value pairs each time,
returning compact ASCII JSON bytes with a trailing newline.

The check compares those bytes with a full graph traversal and an independent
tally from raw slots. It verifies retained snapshots and runs another 144 frames
per seed covering edits to every limit, boundary equality, zero, channel faults,
changing quorums, probe swaps and recovery. A distinct missing-value pattern
for each channel exposes wiring errors even in normally quiet rooms.
