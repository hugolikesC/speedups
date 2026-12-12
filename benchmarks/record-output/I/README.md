# Live event scoreboards

`workload.cases(seed)` returns two sequences of complete snapshots. Each snapshot is a pair of dictionaries. The first maps display labels to version IDs. The second supplies the JSON payload for each active ID. Version IDs belong to one stream. Each snapshot owns its mutable containers, including after an earlier score returns.

## Badminton courts

Four halls each show six active fixtures and two waiting courts. A scorer updates a court after a rally. The display polls once a second for 24 seconds, so a refresh can change just a few rows or repeat the last board. Waiting courts share one status payload.

Each fixture is a single game to 21 with a two-point margin and a cap of 30. The winning side serves next. The server field is the zero-based side index or null after the game. On the first court a scorer records 21–20, undoes that point to restore 20–20, then credits the other side for 20–21. The restored score reuses its earlier ID. The display does not add a clock to unchanged scores.

## Race standings

A display tracks 96 runners by place. Every five seconds, each runner moves at a speed that drifts toward an individual target with a small random variation. Rank follows distance, with ties broken by lower bib number. Each row shows the bib, elapsed seconds, distance, gap to the leader and current kilometre pace. A runner can change rows as rivals pass.

The one-minute reading is provisional. After showing it, the display reinstates the complete 55-second board with its original IDs. The next reading is at 65 seconds. The simulation keeps advancing during the withdrawal. This produces 25 boards from 24 race readings, with new content at every rank on every transition.

## Reproduce

Run from this folder with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

The checks compare serialized payload bytes for every use of an ID, test for shared mutable containers, and verify scoring, ranking, gaps and pace. They also reproduce both draws. Output size includes every complete board, sorting the original labels before JSON escaping, using compact ASCII JSON and one final newline per board.

| Case | Seed | Boards | Rows per board | Output bytes | IDs returning after absence | Unchanged boards |
|---|---:|---:|---:|---:|---:|---:|
| badminton-courts | 1 | 24 | 32 | 68,110 | 1 | 4 |
| badminton-courts | 2 | 24 | 32 | 67,982 | 1 | 1 |
| race-standings | 1 | 25 | 96 | 224,509 | 96 | 0 |
| race-standings | 2 | 25 | 96 | 224,409 | 96 | 0 |

An unchanged board matches the immediately preceding output. A returning ID was absent for at least one intervening board.

Both events are synthetic. Their display labels stay fixed, although the entries behind the labels can change. The traces omit player substitutions and sensor noise. Generating fixtures, assigning versions and checking the snapshots are setup work outside serialization.
