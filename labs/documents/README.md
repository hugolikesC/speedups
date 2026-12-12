# Incremental UTF-8 documents

Process repeated material once, retain the result for later revisions and replay every occurrence in its original order. This folder works on its own with Python 3.10+ and the standard library, including `sqlite3`. It includes two concrete jobs, ASCII HTML escaping and a fixed-width Unicode category index.

From this directory, run the checks and the end-to-end benchmark.

```sh
python3 -B check.py
python3 -B bench.py --rounds 5
python3 -B bench.py --task html --only unicode
python3 -B bench.py --split --rounds 5
```

The command-line renderer reads UTF-8 from standard input, writes the exact result to standard output and optionally sends JSON counters to standard error. It buffers one input document in memory. A cache path is optional and creates a plaintext SQLite file.

```sh
printf 'Résumé < 5' | python3 -B render.py html --stats
printf 'Az4 🧭' | python3 -B render.py category
```

The first result is `R&#233;sum&#233; &lt; 5`. The second is `LuLlNdZsSo`, two ASCII bytes per Unicode scalar. The renderer appends no newline.

## Pick a route

| Available information | Starting point |
|---|---|
| Unrelated documents with a cheap operation | Process the whole document directly. A cache can add substantial overhead. |
| Repeated paragraphs or moved sections | Use `process` with a shared cache and `Policy("paragraph")`. |
| Successive complete snapshots with local edits | Pass the previous `Revision` to `process`. Try the default sparse anchors and fixed blocks. |
| An ordered edit log and a block-local operation | Use `patch` to skip scanning for matches. |
| An edit log and fixed-size independent records per Unicode scalar | Use `ScalarIndex.replace` to compute only the inserted records. |

## Whole snapshots and a reusable worker

Run this example in this directory. When importing from its parent, the same classes and functions are available from `documents`.

```python
from reuse import Edit, MemoryCache, Policy, patch, process
from workloads import transform

cache = MemoryCache()
cfg = Policy("paragraph")
doc = b"north & south\\n\\neast < west\\n\\nnorth & south\\n\\n"
first = process(doc, transform, namespace=b"html-v1", cache=cache, policy=cfg)
assert first.stats.occurrences == 3
assert first.stats.calls == 2
assert first.join() == transform(doc)
assert b"".join(first.layout.blocks()) == doc

revised = b"Introduction\\n\\n" + doc
second = process(revised, transform, namespace=b"html-v1",
                 policy=cfg, cache=cache, previous=first)
assert second.stats.calls == 1
assert second.join() == transform(revised)

third = patch(second, [Edit(0, 12, b"Start")], transform,
              namespace=b"html-v1", cache=cache)
assert third.join() == transform(b"Start\\n\\n" + doc)
```

`worker(block: bytes) -> bytes` must be deterministic and depend only on that block and the settings identified by `namespace`. Include the operation, version and relevant options. Change the namespace whenever the output could change. For Unicode classification include `unicodedata.unidata_version`. Use `MemoryCache` for a session or [SQLiteCache](CACHE.md) for durable reuse. Each call deduplicates within the document even when no cache is supplied. Passing a previous revision provides the immediately preceding results for free. A previous `Layout` supplies only boundary hints.

**Joining outputs is valid when the operation distributes over concatenation at every cut**, including an empty result for empty input. HTML escaping and the category index have this property. A context-sensitive operation, such as sorting lines, normalizing across adjacent combining marks or counting words that span cuts, needs its own merging rule. Use `revision.outputs()` to iterate per occurrence. The library preserves multiple identical occurrences and empty outputs. UTF-8 scalar boundaries do not imply grapheme, sentence, or record boundaries.

## How exact reuse works

1. Splitter options are [documented separately](CHUNKING.md). Fixed chunks take the longest scalar-aligned prefix under the hard cap. Gear and sparse anchors choose cuts from local content. Paragraph mode retains blank-line separators and uses sparse anchors within paragraphs. Defaults are 1,024 bytes minimum, 2,048 target and 4,096 maximum. Fragments at edits and paragraph boundaries may be shorter.
2. With a previous layout under the same policy, the runner first retains disjoint exact prefix and suffix blocks. It seeks further whole-block matches in source order within a bounded window of the expected offset. Four consecutive misses return to ordinary chunking. `lookahead=0` disables interior searches. Short fragments below `min(128, minimum)` are rechunked. No candidate changes the source. A missed match costs work.
3. A layout holds distinct byte strings and an ordered sequence of indices. Full byte equality determines identity. Hashes and CRCs only help select boundaries or narrow lookups. `Layout.verify(data)` checks scalar validity, block limits, index validity, exact equality at each position and full coverage. Replaying the indices is therefore an exact partition of the input.
4. Matching values from the previous revision and the optional cache are looked up by namespace and payload. Only remaining distinct blocks invoke the worker. An optional `concurrent.futures.Executor` can finish blocks in any order. The runner records each future's block and indexes the values by the original layout. A failed worker or invalid value aborts the new cache batch. Workers should be free of side effects.
5. `Stats.processed_bytes` sums the inputs to the distinct worker calls. `cache_hits` counts distinct prior results, and `occurrences - distinct` counts within-document repetitions. `aligned_bytes` counts bytes recovered directly from the previous layout. These are work counts, not measurements of memory or disk traffic.

## Known edits

An `Edit(start, stop, replacement)` replaces the half-open byte interval in the original version. All offsets in one batch refer to that same original input. Sort edits by position with no overlap. Several insertions at the same position retain their listed order. Only legal UTF-8 boundaries and valid byte replacements are accepted. Use previous revisions produced by this library.

`patch` advances once through the previous index, retaining intact long blocks and rechunking the changed parts and short fragments. It checks boundaries and the resulting byte count and does not require a second full input snapshot. A complete rewrite or a document made of short fragments can still need temporary space proportional to its length.

For a worker that emits exactly one record of a fixed width for each scalar, [ScalarIndex](indexed.py) can also retain partial results inside a changed block.

```python
from indexed import ScalarIndex
from reuse import Edit
from workloads import category_index

source = "A😀9".encode()
before = ScalarIndex.build(source, category_index, width=2)
after = before.replace(Edit(1, 5, "é".encode()))
assert after.source() == "Aé9".encode()
assert after.join() == b"LuLlNd"
assert after.processed_bytes == 2
```

The index uses binary search on byte offsets. A strict decode of the shorter side of a cut counts scalars and identifies the corresponding record offset. Unchanged whole pieces retain their input and output bytes. The worker runs only on inserted pieces. The index verifies the record count for new blocks. Independence of each record from its neighbors remains a requirement on the caller. Each replacement copies an array of piece references and offsets. Repeated small edits can fragment the arrays, so rebuild the index when their length becomes a bottleneck. Materializing the output via `join()` always costs work proportional to the output length.

## Measurement

[bench.py](bench.py) generates deterministic histories with [workloads.py](workloads.py). The five ordinary histories contain 20 snapshots totaling 1,968,217 bytes at scale one. They cover repeated sections, insertions into a long section, scattered line edits, unrelated content and multilingual text. The edit session starts from a multilingual snapshot and applies 24 recorded replacements by default. Change `--scale`, `--edits` or `--rounds` for larger runs. `--only` selects a named history or `session`.

* `whole` runs the same optimized worker directly on each complete input. `fixed` and `fixed2k` use exact result caching with 4,096- and 2,048-byte caps. `cdc` uses Gear. `anchor` uses sparse candidate sites. `+align` additionally sees the preceding snapshot's layout and results. All cache-based methods start each history with a fresh memory cache.
* `edit-fixed` and `edit-log` receive known edit offsets and use `patch` with fixed and sparse blocks respectively. Other methods receive full snapshots unless explicitly described as edit-aware. These are different input contracts.
* The timed regions include initial layout, cache creation where applicable, lookup, worker execution, order restoration and full result assembly. Cold time means the first version in a warmed interpreter. Edit time is the sum of subsequent versions. The benchmark reports medians across histories and rotates method order. It generates inputs and edit offsets, computes references, compares every output byte, and releases the final cache outside the timed regions. Ratios use the corresponding direct whole-document time. Separate medians need not add exactly.
* `--split` isolates boundary discovery and list construction. Deduplication and exact reconstruction checks run outside this timing. Reduced fresh bytes are useful for expensive workers even when splitting itself is slower. Measure the whole job before choosing a policy.

The memory cache has no eviction. Both cache types retain original contents and results. Keep namespaces and storage separate where needed for data isolation. No timings include external calls.
