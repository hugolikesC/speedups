# Flexible strip telemetry

A motion-capture rig tracks twelve markers along each of four flexible strips. A client wants a complete geometry report at 120 Hz. This synthetic recording covers one second of horizontal motion and travelling bends. A local seeded generator selects the strip phases and adds up to 30 micrometres of measurement noise per coordinate. The model assumes all markers are visible and numbered consistently.

## From coordinates to a report

`case(seed)` returns `initial, nodes, targets, names, frames`. Each strip occupies 36 consecutive input slots in marker order, with an integer x, y and z in micrometres for each marker. The first edit is empty. Each later dictionary replaces just the coordinates that changed since the previous sample.

Each strip contributes 17 metrics.

* Eleven gaps give the Euclidean distances between consecutive markers, rounded down to whole micrometres.
* Path and largest gap are the sum and maximum of those eleven rounded distances.
* Span measures straight from the first marker to the last, rounded down.
* The three centroid coordinates are arithmetic means rounded toward negative infinity.

The graph uses three differences, three squares, a sum and an integer square root per distance. Each square consumes the same difference twice. Five reductions per strip bring the total to 404 nodes, or 48,480 evaluations for a complete traversal of all 120 frames.

`direct(initial, names)` keeps its own coordinate array. On every `apply(edits)` it recomputes all 68 metrics in strip order and returns a fresh complete JSON array of name and value pairs as ASCII bytes with one trailing newline.

The constructor sorts the original names and quotes them once with the JSON encoder. It doubles any literal percent signs in these labels before building a byte template with one `%d` field per metric. A fixed `itemgetter` puts the current values into label order. All varying tokens are exact integers, so ordinary signed decimal formatting matches compact JSON. This shortcut depends on distinct fixed names and integer values. Only the current coordinates and fixed layout persist across frames.

## Reproduce

Run `python3 -B check.py` with Python 3.10 or later. The check compares every frame with a full graph traversal and the standard JSON encoder. It also verifies distance and mean bounds, repeats empty edits, retains old results, and exercises unusual labels, coincident markers and a large squared distance just below a perfect square.

| Seed | Changed coordinates | Changed node argument tuples | Changed metrics | Total bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 17,135 / 17,136 | 47,997 / 48,076 | 8,037 / 8,092 | 291,037 |
| 2 | 17,135 / 17,136 | 48,011 / 48,076 | 8,043 / 8,092 | 291,014 |

Changes compare adjacent frames over 119 transitions. Byte counts include the initial report. A per-node cache keyed by the most recent argument tuple can skip just 79 or 65 evaluations after initialization. A method that shares results across nodes or looks further back could find other reuse. These counts describe two simulated traces and make no prediction about elapsed time.
