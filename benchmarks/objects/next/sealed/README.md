# Five synthetic flat-record exports

Run `workloads.cases(seed)` to prepare an insertion-ordered dictionary mapping each stream name to a list of snapshots. Each snapshot is a separate, mutable Python dictionary. The generator uses a separate `random.Random` instance per stream. It consumes no global random state and needs no files or network access.

Use the existing order of every record. Keys are plain strings. Values are plain strings, signed 64-bit integers, booleans or `None`. All records are valid. This workload measures complete objects with known values. Generation, file transport and parsing are distinct operations.

## Reproduce

From this directory run the standard-library checks on Python 3.10 or later.

```sh
python3 -I -B -S check.py
```

An optional check uses two already installed libraries.

```sh
python3 -B check.py --libraries
```

The expected reply for each input is the following byte string, with no final newline.

```python
import json

expected = json.dumps(record, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8", "strict")
```

The checker hashes the concatenation of these complete replies in stream order. It also verifies exact input types, distinct dictionaries, changing field sets, relative reordering of fields common to every snapshot and at least one change of type at the same key. Mutating an old snapshot must leave a fresh generation unchanged.

## Workload sizes

The counts below are for the two reproducibility seeds. The byte columns cover compact UTF-8 replies only.

| Stream | Records per seed | Bytes at seed 1 | Bytes at seed 2 |
|---|---:|---:|---:|
| `cold-chain` | 416 | 62,852 | 63,079 |
| `locale-pack` | 320 | 82,334 | 84,507 |
| `bike-docks` | 256 | 293,185 | 297,142 |
| `ledger` | 320 | 69,361 | 68,379 |
| `publication` | 140 | 216,981 | 216,074 |

* **Cold chain** exports a compact refrigerator log. A missed probe yields a null reading, loading adds a dock field and active alarms move forward.
* **Locale pack** exports a translation review queue. A source dialog and four locale entries share a ticket. Paths, quotation marks, tabs, line breaks and multilingual text exercise escaping and UTF-8 conversion.
* **Bike docks** exports an availability board with dozens of station names. A few counts change on each update. Maintenance can remove stations, and restored stations reappear at the end.
* **Ledger** exports synthetic kiosk journal entries. Large integer identifiers, signed amounts in cents, discounts and pending amounts produce different field sets.
* **Publication** exports route descriptions with titles, summaries and longer paragraphs. Editions vary paragraph separators and metadata. Featured items move the body ahead of other fields.

The same output hashes were checked on CPython 3.10, 3.13 and 3.15. On CPython 3.13 the replies also matched orjson 3.13.0 and ujson 5.13.0 with UTF-8 text enabled and forward-slash escaping disabled.

## Interpretation

These are synthetic patterns. Two seeds give variations of the same five designs. A total over all streams gives more weight to wide boards and longer articles. A per-stream comparison shows where differences occur. There are no identical complete replies within a checked stream, though many labels and values recur. Results cannot establish costs for nested objects, invalid inputs or every production traffic mix.
