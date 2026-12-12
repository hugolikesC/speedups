# From committed Python files to ordered JSON replies

`records.build(repo, revs, job)` prepares an output workload and the exact
bytes expected for every revision. Pass a `pathlib.Path` to a trusted local
SHA-1 repository, full lowercase commit IDs, and either `lines` or
`structure`. IDs may repeat or jump between branches. An empty sequence
gives two empty lists.

```python
import json
from records import build

sample, expected_outputs = build(repo, revs, "structure")
for (paths, values), answer in zip(sample, expected_outputs, strict=True):
    rows = [[p, values[paths[p]]] for p in sorted(paths)]
    wire = json.dumps(rows, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    assert wire + b"\n" == answer
```

Each element of `sample` contains two complete, fresh dictionaries.

- `paths` maps lowercase hex-encoded raw path bytes to the exact integer
  represented by the corresponding 20-byte Git blob ID in big-endian
  order. To restore the ID, use `key.to_bytes(20, "big").hex()`.
  These integers may require 160 bits. Every copy of the same blob has
  the same ID across paths and revisions.
- `values` maps each distinct current ID to its JSON-compatible check
  result. Different blobs can have the same result and retain separate
  IDs. There are no entries for absent blobs. Treat the nested arrays
  as read-only.

Only regular and executable files ending in lowercase `.py` qualify.
The `lines` result counts bytes, physical lines and tabs. The `structure`
result contains a top-level statement count and definition list, or a
syntax diagnostic. Missing positions become JSON null. Parser versions
can change these results.

## Exact replies

Each entry of `expected_outputs` is one compact ASCII JSON array followed
by one LF, matching the [snapshot encoder](../../../labs/history/restart/snapshot.py).
Every pair contains a hex path and its result. Paths sort by raw bytes,
which gives the same order as sorting the lowercase hex strings. The
path dictionary preserves Git's listing order, which often already gives
sorted keys. The workload does not deliberately scramble paths.

The extractor invokes the [full reference](../../../labs/history/restart/oracle/reference.py)
on the current commit alone. It serializes those rows independently of
the map join. A second tree listing supplies IDs. Each join checks the
complete path set and agreement of all results sharing an ID. The
extractor completes the frame before requesting the next commit. Git
identities are assumed trustworthy. It reads local Git objects without
checking out, importing or executing archived files. All helper imports
come from this lab's trusted source tree.

## What a comparison measures

A timer operating on `sample` starts after Git access, object decoding,
file checking, path conversion to hex, identity conversion to integers,
dictionary construction and preparation of reference replies. These
inputs are already resident. Include the formatter's own setup, state
updates and complete answer construction when comparing methods.
A gain in this stage alone cannot establish an end-to-end improvement
in live Git scans. Retaining all input and output snapshots is an
offline benchmark cost.

Run `python3 -B -bb check.py` here with CPython 3.10+ and Git 2.29+.
The tests create a temporary bare repository and compare the complete
bytes against the original worker. They cover repeated revisions,
empty input and snapshots, moves, duplicate blobs, equal answers from
different blobs, leading zero bytes in IDs, non-UTF-8 and multiline
paths, Unicode identifiers, syntax diagnostics and excluded file types.
No actual study histories or timing data are needed.
