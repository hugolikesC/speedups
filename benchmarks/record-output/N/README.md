# Swatch matches and paper filters

Both views return a complete catalog snapshot after each stock poll or
filter click. A missing fabric usually affects only a few saved searches.
Selecting a paper format can change the counts beside almost every other
option.

## Saved swatch matches

`n-swatch-matches` tracks 60 sample searches against 144 fabric SKUs.
Each swatch has an eight-bin colour histogram representing 64 pixels.
Twenty searches use existing swatches and the rest use new samples.
Each result includes the query histogram, four available matches in order
of increasing squared Euclidean distance and a flag for an exact match.
Lower SKU numbers win ties. Two backings of the same print deliberately
share a histogram in each supplier lot.

Six pinned names point to the corresponding saved results. The pinned set
rotates twice. The 18 stock polls cover single items, a supplier hold,
partial restocks and unchanged polls. For example, the first sample
initially matches both SKUs 1 and 2 exactly. Removing SKU 1 changes its
list, and restocking it restores the original version.

## Paper catalog filters

`n-paper-facets` follows 24 views of 2,040 paper products. Each product
has one value in each of seven groups and a pickup flag. Selecting two
sizes accepts either size. Selecting a finish as well requires that finish.

Each option shows the number of matching products and how many offer
pickup. The count ignores the current selection in that option's own
group. For example, after choosing A4 and matte paper, the Letter count
still shows how many matte products come in Letter. All 59 options stay
visible, including zeros. A separate Results row applies every filter
and lists the active selections. Toggling options off or clearing all
filters can restore earlier versions.

## Snapshot format and checks

`workload.cases(seed)` returns a dictionary of named streams. Each stream
is a list of `(table, values)` pairs. For each name in `sorted(table)`,
emit `[name, values[table[name]]]`. Encode the resulting list as compact
JSON with ASCII escapes and one final newline.

Inventory generation, ranking, counting and ID assignment happen during
setup. Each stream assigns an integer ID to the complete record tuple
and remembers it across absences. Equal records share an ID across names.
Each snapshot rebuilds its containers and includes only active IDs.
Treat the returned data as read-only. The inventories and click sequences are synthetic.

Run from this directory with Python 3.10+ and the standard library.

```sh
python3 -B check.py
```

The check recomputes matches with squared norms, dot products and repeated
minima. It verifies facet counts with a separate bit set for each option.
It compares full ASCII JSON bytes including the final newline, checks
nested storage for accidental sharing and verifies each ID across the
whole stream. A return counts once per snapshot when an ID was seen
before but was entirely absent from the previous snapshot.

Case | Seed | Snapshots | Names each | JSON bytes | ID returns
---|---:|---:|---:|---:|---:
Swatches | 1 | 18 | 66 | 221,435 | 40
Swatches | 2 | 18 | 66 | 221,826 | 35
Paper | 1 | 24 | 60 | 90,115 | 506
Paper | 2 | 24 | 60 | 90,114 | 482
