# Trying selective route updates

Place [transfer.py](transfer.py) next to [replay.py](replay.py). It needs Python 3.10 or newer and the standard library.

```sh
python3 -B transfer.py --check --trials 1
python3 -B transfer.py --trials 7
python3 -B transfer.py --trials 7 --json
```

## Use the dashboard

```python
from transfer import Local, ORIGINS, inputs

edges, base, events = inputs("mixed")
board = Local("hybrid", edges, base)
for name, patch, limit in events:
    rows = board.update(patch, limit)
    print(name, ORIGINS[0], rows[0], board.calls)
```

The fixed 8 by 8 grid has directed local links and diagonal services. The base timetable is one byte per link. A patch maps indices in `edges` to replacement minutes, with zero closing a link. Supply all changes together. Every origin must reach all stops. Cutoffs are nonnegative integers. Each dashboard row gives the count of **other** stops within the cutoff, total minutes to all stops and the longest trip. Calling `update` returns a private copy of those values. Use a fresh instance for a different topology or travel-time rule.

Local modes share the same Dijkstra solver. `full` runs every origin after every request. `memo` stores rows by exact timetable bytes and dashboards by timetable and cutoff. `labels` checks only the current rows. `hybrid` first tries the exact cache, then checks the current rows on a miss. `pilot` deliberately tests a shortcut. For at least 64 assignments it rebuilds all rows if the first origin fails its check. That choice preserves the answer and can waste work on unrelated origins.

For the general engine, construct `Replay(db, edges, base)` inside a `with Store(":memory:") as db` block. Link order is part of the versioned namespace. A map source supplies 12 route computations. Their results and a shared cutoff feed 12 summaries, then one final dashboard. The session uses update mode throughout.

## When a route row is safe

For old distances `d` from one origin, check every changed open link for `d[v] <= d[u] + w(u,v)`. Unchanged links already meet that condition. Summing these inequalities along any new path proves it takes at least the recorded time.

Every stop except the origin also needs an incoming link achieving equality. If an old equality link changed, inspect all incoming alternatives in the **final** timetable. Other stops retain a witness. Following witnesses strictly decreases the labels because durations are positive, so the chain reaches the origin. Reversing it constructs a path of the recorded length. Together the checks are necessary and sufficient. They certify distances and their summaries. They make no guarantee about which path is chosen.

## Inspect the measurements

[Raw samples](transfer-samples.json) are grouped by workload, method and trial. Times are nanoseconds. Each trace entry lists event name, number of link assignments, edit time, remaining request time, Dijkstra calls and either a local decision or replay counts in visited, executed, hit order. Reproduce the recorded tables without timing anything.

```sh
python3 -B - <<'PY'
import json
from transfer import display
with open("transfer-samples.json") as stream:
    display(json.load(stream))
PY
```

Cold includes setup. Warm includes every later request. Edits and the second request overlap those columns. Total adds generation and teardown to cold and warm. The retained counts describe reusable rows or storage records, excluding Python and SQLite overhead. Output checks are interleaved with timed requests. Every trial starts empty. For this fixed network the mixed sequence stores 31 row objects with the hybrid and 96 with memoization. Each represents 30 unique distance vectors because two independently computed results can have equal contents.
