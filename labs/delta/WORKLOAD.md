# Synthetic version and edit workloads

[workload.py](workload.py) builds deterministic event logs and complete UTF-8 document revisions using only the Python 3.10+ standard library. Every record is generated locally from a seed. The module never opens a document or executes the generated source text.

## Small examples

```python
from dataclasses import replace
from itertools import pairwise
from workload import Config, edits, generate

cfg = Config(seed=7, turns=64, document_bytes=512)
versions = list(generate(cfg))
linear = list(generate(replace(cfg, append_only=True)))
patch_log = list(generate(replace(cfg, snapshots=False)))
sparse = replace(cfg, document_bytes=2048, edit_sites=4, site_seed=42, repeat_rate=0)
for before, after in pairwise(edits(sparse)):
    assert isinstance(before, bytes) and isinstance(after, bytes)
```

The example with seed 7 produced one root, 55 sequential appends, four forks and four returns to saved branches. The first line of its second version replaces the first stock record in the manifest. All documents are synthetic. Inventory rows include stock counts, prices in cents, reorder flags, nulls, quotation marks, accents, non-Latin text and emoji.

## Event contract

`generate(cfg)` yields exactly `cfg.turns` JSON-compatible dictionaries.

| Field | Interpretation |
| --- | --- |
| `seq` | Zero-based version number in creation order. |
| `parent` | Earlier version whose complete event history is inherited. The root uses −1. |
| `append` | Ordered list of new event objects. These are the only events added by this version. |
| `metadata` | Route, branch number, depth including the root, and resulting record count. |

The root contains a `document.snapshot` with the path and the full document in `content`. Each later version contains one or more `document.splice` events, followed by a snapshot when enabled. A splice replaces `remove` complete lines starting at the zero-based line offset `at` with the strings in `lines`. Each string includes its trailing newline. The operation label describes a quantity adjustment, relocation, insertion, append, removal, reorder or unchanged revision.

For an exact replay, start with the named parent. Apply splices in order and compare the resulting text to the next snapshot. Keep strings byte-exact, including composed and decomposed accents. This small reference retains all versions to simplify inspection.

```python
texts = {-1: ""}
for version in generate(cfg):
    lines = texts[version["parent"]].splitlines(keepends=True)
    for event in version["append"]:
        if event["type"] == "document.splice":
            start = event["at"]
            lines[start:start + event["remove"]] = event["lines"]
        elif version["parent"] == -1:
            lines = event["content"].splitlines(keepends=True)
        else:
            assert "".join(lines) == event["content"]
    texts[version["seq"]] = "".join(lines)
```

## Parameters and comparison cases

- `Config(seed, turns, document_bytes)` accepts integers. The first document reaches the byte target at a whole-record boundary. Fixed headers may exceed tiny targets. Later revisions can grow or shrink. Use actual byte lengths for ratios.
- `document` selects `"inventory"` for JSON Lines, `"markdown"` for a table or `"source"` for a Python dictionary.
- `append_only=True` makes every parent equal to `seq - 1`. The documents can still be edited. This tests linear event appends without changes of branch.
- `snapshots=False` keeps only the root snapshot and subsequent splices. With the same seed the versions have identical parents and reconstructed documents in either mode.
- `branch_rate` controls forks from recent noncurrent versions. On turns without a fork, `revisit_rate` controls switching back to another saved branch tip. Eligibility depends on available history. The generator retains at most `history_window` recent versions and `max_branches` live tips. Previously emitted parent references remain valid even after eviction.
- `edit_lines` bounds the size of each splice. With `edit_sites=1`, changes include both replacements and structural edits. Larger counts put one replacement in each of several disjoint row ranges when enough rows exist. `site_seed` controls their positions independently of branch selection. Setting `repeat_rate=0` excludes unchanged revisions.

`edits(cfg)` always follows one linear history. It yields the initial bytes and then one complete UTF-8 snapshot per turn, giving exactly `turns` adjacent before/after pairs. For `append_only=True`, its first `turns` snapshots equal the corresponding reconstructed versions. Matching single-site, multi-site and unchanged cases helps separate lookup overhead from the cost of rebuilding changed content.

The generator streams versions and shares unchanged rows internally. Building a list of all versions, joining full documents, parsing JSON and checking correctness can each dominate small measurements. Measure them separately from the operation under test.

Run `python3 test_workload.py` or call `test_workload.run()` for the independent replay, configuration, branch, Unicode and mutation checks. These checks use small fixtures and print no document content.
