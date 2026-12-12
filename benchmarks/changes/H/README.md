# Two changing transit feeds

`cases.py` uses Python 3.10+ and the standard library. `cases(seed)` yields
two tuples of a name, evaluator, initial dictionary and list of frames.
All routes, groups and updates are synthetic. Each stream uses its own
seeded generator. Apply the full edit dictionary before answering the
ordered request list, including duplicates. An edit of `None` deletes a key.
The evaluator gets only a request ID and a lookup returning `None` for
missing keys.

**Diversions.** A board follows posted directions to a port for up to four
legs. The result is an integer travel time or `None` when a link is missing
or suspended. Each leg incurs its zone delay, so a journey can read the
same key twice. A local edit can affect one origin while a central delay
can affect 49. An annex opens during a frame with no requests. A diversion
hides a revised ordinary link until the override is removed.

**Connections.** Groups seek space on a departure in the 30 minutes starting
when they are ready. Twelve lines run every ten minutes from minute 0
through 170. An immediate connection returns integer `0`, no suitable
departure returns boolean `False`, and an unknown forecast returns `None`.
Availability queries consume no seats. Sparse forecast revisions surround
18 rounds revising 88 of 96 forecasts. Revisions can leave values unchanged.

## Check locally

```sh
python3 -B check.py --seed 430 --timings
```

The checks work backward from the port and enumerate published departures
independently. They compare exact result types, check input preservation,
trace changing reads and test 3,330 schedule boundaries.

| Feed | Frames | Requests | Peak IDs reading one key in a frame | Direct median |
| --- | ---: | ---: | ---: | ---: |
| h-diversions | 52 | 2,601 | 49 | 3.66 ms |
| h-connections | 40 | 3,840 | 5 | 2.20 ms |

These figures come from one local nine-run direct replay with seed 430.
Times include copying initial state, applying edits and producing every
list. Generation and correctness checks are separate. The model assumes
complete edit logs and measures no cost for discovering changes.
