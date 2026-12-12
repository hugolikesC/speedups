# Build graph edits and build results

Run `python3 -B check.py` in this directory with Python 3.10 or later. Both
synthetic workloads use only the standard library.

```python
from workload import cases

streams = cases(1)
table, values = streams["build-graph-edits"][0]
target = values[table["//bin:editor"]]
```

Each stream contains full snapshots. The table maps names to version IDs.
The values dictionary maps each live ID to its JSON payload. Treat both
dictionaries and their contents as read-only.

## What changes

**Build graph edits** follows an editor refreshing target definitions while
12 libraries enable warnings as errors one by one. A rollback restores two
earlier versions. Reapplying the changes restores two more. Tests include
a temporary locale fixture and a renamed label. An executable has a default
alias. Edges store target names, so editing compiler flags leaves declarations
of dependents intact. This models the graph view before rebuilds.

**Build matrix results** follows 36 independent jobs across three platforms
for each of three revisions. Thirty-second polls report queueing, compilation,
testing and packaging. A job-local failure skips its remaining stages.
The three successful CLI jobs supply release aliases. Promoting the second
release removes all copies of the first release's IDs for two polls. A rollback
then restores them. Artifact paths are relative to the revision. The model
assumes enough workers for the planned starts and omits retries.

## Input checks

| Case | Snapshots | Names per snapshot | Output bytes, seeds 1 / 2 | Changed names, seeds 1 / 2 |
| --- | ---: | ---: | ---: | ---: |
| `build-graph-edits` | 18 | 39–40 | 106,517 / 106,517 | 20 of 677 / 20 of 677 |
| `build-matrix-results` | 24 | 36–39 | 224,439 / 224,777 | 560 of 882 / 553 of 882 |

Bytes include every full sorted response and its final LF. Changes count
additions, removals and version changes over the union of names in each
adjacent pair. A rename counts twice. The checker also verifies the dependency
graph, reconstructs jobs from observed durations, checks reordered snapshots
and compares deterministic replays.

Version IDs are local to each case. During input construction the generator
interns exact compact JSON text in insertion order and decodes fresh objects
for each frame. The checker rejects shared mutable containers across frames.
This setup assumes a producer that supplies trustworthy versions. Manufacturing
versions through serialization in a live system could consume any savings.
These counts describe inputs and give no timing result.
