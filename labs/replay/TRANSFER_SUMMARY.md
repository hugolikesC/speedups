# When a timetable change can skip route searches

A shuttle dashboard needed **31 shortest-path searches instead of 156** across 13 requests. The fastest method, a hybrid, combines a timetable cache with a proof that old travel times still apply. It took **1.489 ms** for the sequence, against **5.527 ms** for full recomputation and **3.523 ms** for an exact timetable cache. The median paired speedups were **3.63×** and **2.37×** respectively.

## What changed

The [application](transfer.py) runs Dijkstra’s algorithm on a synthetic network of 64 stops and 322 directed links. For each of 12 origins, the dashboard shows how many other stops are within a time limit, the total travel time to all stops and the longest trip.

One change to the timetable can reach all 12 searches in the [replay engine](replay.py). Changing only the cutoff reaches just the summaries and the final dashboard. Delaying an already slow service made the general engine repeat all 12 searches. None of the shortest travel times changed.

For each origin, the local method checks whether any revised link offers a faster arrival than the saved time. It also checks that stops losing a shortest incoming link still have an equally good alternative in the final timetable. The first check rules out faster paths. The second proves a path of the saved length exists. Follow the links that achieve each saved time backwards, and the times strictly decrease until the origin. This requires positive travel times on open links. A failed check triggers a new search for that origin.

## Measured costs

The mixed sequence includes a repeat, a cutoff change, delays, a new express service, a closure, a reroute, reversions and a full replacement followed by a small edit. Times are separate medians in milliseconds over seven rounds in shuffled method order.

| Method | Cold | Unchanged repeat | Later requests | Lifetime | Searches |
|---|---:|---:|---:|---:|---:|
| Full rebuild | 0.438 | 0.410 | 4.987 | 5.527 | 156 |
| Exact timetable cache | 0.425 | 0.002 | 2.971 | 3.523 | 96 |
| Check current distances | 0.446 | 0.003 | 1.679 | 2.252 | 48 |
| First-origin pilot | 0.438 | 0.002 | 1.911 | 2.473 | 59 |
| Cache plus distance checks | 0.440 | 0.002 | 0.926 | 1.489 | 31 |
| Live SQLite session | 1.234 | 0.009 | 5.703 | 7.151 | 96 |

The hybrid spent 0.109 ms generating inputs and 0.028 ms on setup. Setup is part of cold. Applying 793 link assignments took 0.038 ms across the requests. The repeat is part of later requests. Lifetime includes input generation, setup, all requests and teardown. Output validation and storage counts are untimed.

In the mixed run, SQLite held 165 records and 9,831 bytes of tagged output in memory. The byte count excludes database overhead and live Python objects.

## Where shortcuts lose

The pilot rebuilt every row if the first origin failed its check on a patch of at least 64 links. One 70-link patch changed only that first origin. The pilot did 11 unnecessary searches.

Polling once more after every update gave the hybrid a **7.19×** paired speedup over full recomputation. General replay also won at **1.51×**. With six new timetables after the initial run, every method needed 84 searches. Full recomputation took 3.217 ms, the hybrid 3.462 ms and replay 6.667 ms.

Across eight timetables, the hybrid retained 31 row objects and the exact timetable cache retained 96. Both represented 30 distinct distance vectors. Keeping only the current distances takes 12 rows. The history grows with new timetables.

All 23,184 distance rows and 1,932 dashboards matched an independent Floyd–Warshall reference. An extra check covers all 173,056 transitions between 416 strongly connected three-stop maps where links take one or two minutes or are closed.

## Reproduce

See the [guide](TRANSFER.md) and [raw trials](transfer-samples.json). Run beside the replay engine with Python 3.10 or newer.

```sh
python3 -B transfer.py --check --trials 1
python3 -B transfer.py --trials 7
```