# Exact deltas for versioned logs and documents

A warehouse can keep 96 versions of its stock log by saving each new entry and the prefix it follows. A document editor may only have the before and after files. If the editor knows the write offsets and the size stays fixed, it can update only the affected pages.

| Input available | Use | Work avoided |
| --- | --- | --- |
| Original event objects and their parent versions | [version_log.py](version_log.py) | Serializing, rehashing, copying and scanning already shared log entries |
| Two arbitrary byte strings | [byte_delta.py](byte_delta.py) | Sending duplicate regions, including some that have moved |
| Fixed-length state and known offsets | [paged.py](paged.py) | Reading or hashing all unchanged pages |
| Two files | [delta_files.py](delta_files.py) | Writing a full snapshot for every small revision |
| Only new rows, an agreed base and a guaranteed append order | Ordinary append | All framing overhead when recovery checks are unnecessary |

All three codecs are standalone Python 3.10+ standard-library modules. They use immutable input snapshots. A patch needs its specified base. Keep a starting snapshot and the required intervening patches, or keep the base versions that later patches reference.

## Run locally

```sh
python3 check.py
python3 bench.py --rounds 5
python3 bench.py --rounds 5 --json
```

See [the short performance report](SUMMARY.md) for a worked comparison. The checks and benchmark use deterministic synthetic data. They make no external calls. Run tests with assertions enabled. The benchmark measures batches on one process, verifies reconstruction before timing and reports medians after a warm-up. Use `--seed`, `--versions`, `--pairs` and `--size` to vary the workload. The last option sets the approximate starting document size in bytes. The fixed-size write control defaults to one MiB and uses its own `--page-mib` option. Choose modest sizes since the comparison retains complete snapshots too.

To work with two existing files, give each output a fresh path.

```sh
python3 delta_files.py pack old.bin revised.bin change.bdl
python3 delta_files.py apply old.bin change.bdl restored.bin
python3 delta_files.py compare revised.bin restored.bin
```

`compare` streams binary blocks and exits with 0 for equal or 1 for different. Input errors exit with 2. Packing and applying read files into memory. By default applying permits a result up to 64 MiB. Set `apply --max-bytes N` for a different output limit. This limit does not bound total process memory. Use `pack --paged` for equal-length snapshots in the page format. Use `pack --log` only for snapshots in the exact JSON Lines format below. Independently read files have no shared history, so selecting the log format this way still scans both inputs.

## Working with event histories

```python
from version_log import ROOT, common, diff, equal, load, restore, shared

opening = ROOT.extend([{"sku": 7, "units": 5}, {"sku": 12, "units": 8}])
west = opening.append({"sale": 7})
east = opening.append({"restock": 12})
assert common(west, east) == shared(west, east) == 2

# A receiver with a separate copy of the old branch can change branches.
replica = load(west.dump())
wire = diff(west, east)
replica = restore(replica, wire, max_bytes=1_000_000)
assert equal(replica, east)
assert replica.items()[-1] == {"restock": 12}
assert replica.dump() == east.dump()
assert west.prefix(2) is opening

# With the original parent saved, send only each branch's new entry.
from version_log import Archive
archive = Archive(load(opening.dump()))
assert equal(archive.apply(diff(opening, west)), west)
assert equal(archive.apply(diff(opening, east)), east)
archive.discard(opening)
```

Use one cursor per live version. Appending returns a new cursor and freezes the event's bytes. Mutating the source dictionary or the detached list from `items()` cannot change the stored event. `len(cursor)` counts records and `cursor.byte_size` counts encoded bytes. Use `equal` for exact content comparison. Use `is` for identity.

The representation is compact UTF-8 JSON with one object per line, one final LF per object and no byte order mark. The empty log is zero bytes. Object keys are strings and keep insertion order. Nested lists, dictionaries, strings, finite numbers, booleans and null are accepted. The encoder uses `ensure_ascii=False`, `allow_nan=False` and compact separators. `load` checks the original bytes against that representation. It rejects duplicate keys, alternative escapes, extra whitespace and incomplete records. Key order, Unicode composition, integer versus float and signed zero can all change encoded equality. For exact preservation of an existing file with other formatting, use the byte codec.

### How revision selection works

Each event stores its own encoded line, cumulative length, a chained SHA-256 digest and two references to older entries. One points to the parent. The second skips a block. When two adjacent blocks of equal length w precede a new event, it combines them into a block of length 2w+1. Otherwise the new block has length one. Choosing the skip link costs constant time per append.

Skip lengths have the form 2^r−1. Following skips from a tip gives increasing lengths, with a possible equal pair at the beginning. A prefix lookup skips whole blocks until the requested split lies in a block, then steps over its root and encounters two equal smaller blocks. At each lower level it can skip at most one whole sibling before descending again. Thus `prefix` takes O(log(n+1)) pointer steps on n events, with no copied records.

`shared` aligns two depths. At equal depth the jumps have the same length. If they land at different nodes, the fork must be farther back and the algorithm can take both jumps. Otherwise it takes one parent step on each side to avoid jumping past the fork. This gives a logarithmic shared-ancestor search. `common` additionally compares unshared bytes to handle independently rebuilt records. Different first events at the fork give a quick stop. When those first events match, the algorithm compares successive doubling blocks, working backwards within each block to find its earliest mismatch. Equal independent copies require a full scan. See [the proof and operation counts](VERSION_LOG_AUDIT.md). `equal` rejects mismatching metadata immediately and checks actual bytes up to a shared ancestor on a digest match.

The JLD1 frame uses four magic bytes, an unsigned big-endian 64-bit retained event count, 32 bytes each for the base and result digests, then the complete new lines. The initial digest is SHA-256 of the four magic bytes. Each step hashes the previous raw digest concatenated with the next encoded line including its LF. A pure truncation takes exactly 76 bytes. A normal append adds 76 bytes to the new records. A branch switch can resend its whole unshared suffix. If the receiver has saved the actual parent, diffing against it usually avoids that extra work. A missing or wrong parent raises an error. `Archive.apply` looks up the parent by digest in the patch and keeps each verified distinct revision. Use `discard` to drop lookup entries. Older records can still be reachable from newer branches.

## Working with arbitrary bytes

```python
from byte_delta import DeltaIndex, decode, encode

old = b"row-0\n" * 1000
new = old[:192] + b"one insertion\n" + old[192:]
patch = encode(old, new)
assert decode(old, patch, max_output_size=len(new)) == new

# Reuse the same base across independent candidate revisions.
index = DeltaIndex(old)
for candidate in (new, old[::-1], old + b"last\n"):
    assert index.decode(index.encode(candidate)) == candidate
```

The encoder first searches for long matching edges and nearby unchanged runs. On more difficult edits it builds a sparse index of candidate anchors. It verifies actual byte matches, extends them in both directions and writes copy commands or literal data. The search is heuristic and may miss good matches. A literal body replaces any delta body that would take as much space as the target. This limits expansion to 49 bytes per BDL1 frame.

The 49-byte header records the magic, mode, base and target byte lengths, the first 16 bytes of each SHA-256 digest and a CRC-32 over the header fields and body. Lengths and offsets are big-endian. Commands store a 31-bit positive length and a copy flag. A copy adds a 32-bit offset into the base. Copies span at least 16 bytes. A literal adds its own bytes. Two consecutive literal commands are invalid. The decoder checks command and copy bounds, complete input consumption, the resulting length and the target digest. Each document is limited to 2^31−1 bytes by this implementation.

## Small writes to large fixed-size documents

```python
from paged import Snapshot, diff, equal, restore

before = Snapshot.from_bytes(bytes(1 << 20))
after, patch = before.transact([(4094, b"edit"), (4096, b"OK")])
assert after.read(4094, 4098) == b"edOK"
assert before.read(4094, 4098) == bytes(4)
assert patch == diff(before, after)
assert equal(restore(before, patch), after)
```

Each snapshot is a 16-way tree over 4,096-byte pages. A write copies touched pages and rebuilds their paths to the root, with at most one new copy of each affected page per batch. Later writes in the same batch win overlaps. Bad offsets or an interrupted input leave the prior snapshot intact. The document length is fixed. `read(start, stop)` uses strict half-open bounds. `dump()` produces a complete copy of the bytes.

`update(writes)` returns the next version. `transact(writes)` also constructs its patch, using the minimum and maximum touched offsets on each modified page. Comparing already built snapshots skips shared nodes, checks differing leaves byte for byte and uses the same encoding. An equal digest alone never decides equality. Independently built snapshots lack shared nodes and can require a full traversal.

PGD1 has an 80-byte header containing magic, 64-bit length, two 32-byte root hashes and CRC-32 of the other fields and body. Page hashes are SHA-256 of a zero byte and page contents. The empty document has a single empty page. Each internal hash covers the byte 0x01 followed by up to sixteen child hashes in order. A write record uses an absolute 64-bit offset, a 16-bit positive length and replacement bytes. All integers are big-endian. No record crosses a page. The encoder splits changed spans at unchanged gaps longer than the ten-byte record overhead. This minimizes the bytes for disjoint replacement runs within a page. Shorter gaps cost less to include, and ten-byte ties are merged. The decoder accepts other ordered disjoint decompositions within the total size bound. At most 80 bytes plus ten per page are added to a full replacement.

## Limits common to the formats

The checks detect accidental damage and wrong bases with stored digests. They provide no sender authentication or confidentiality. A decoded size limit counts the final payload. Memory for indexing and processing can be higher. All live cursors or snapshots retain their reachable histories or blocks. Dropping obsolete tips releases their unique data when nothing else retains it. Throughput on independently reloaded files can differ greatly from updates to already indexed versions.

## What the measurements mean

[bench.py](bench.py) reports aggregate bytes and median milliseconds per batch. [WORKLOAD.md](WORKLOAD.md) describes the generated inventory records. This example used `python3 bench.py --rounds 5` with seed 7, Python 3.15.3 and zlib 1.2.12. Each method ran once to warm up. The separate comparison against reference bytes ran outside the timed loops. These are in-memory measurements. File access, transmission and peak memory are outside the benchmark. Numbers below use one run, so small timing differences should be treated cautiously.

### Event histories

| 96 changes from a 32,849-byte log | Linear bytes | Branching bytes | Linear encode / restore, ms | Branching encode / restore, ms |
| --- | ---: | ---: | ---: | ---: |
| Join encoded rows | 4,223,665 | 3,771,322 | 0.288 / — | 0.258 / — |
| zlib level 1 on snapshots | 590,306 | 555,806 | 10.031 / 2.192 | 8.395 / 2.063 |
| Flat prefix control | 21,704 | 36,928 | 0.113 / 0.072 | 0.141 / 0.080 |
| JLD1 from previous | 28,232 | 43,456 | 0.025 / 0.679 | 0.045 / 1.174 |
| JLD1 from retained parent | 28,232 | 27,846 | 0.024 / 0.695 | 0.025 / 0.688 |
| Continuous zlib over previous JLD1 frames | 6,918 | 7,868 | 0.580 / 0.790 | 0.639 / 1.290 |
| Known appends | 20,936 | — | 0.004 / 0.050 | — |
| Continuous zlib over known appends | 3,006 | — | 0.300 / 0.129 | — |

The initial checkpoint is already available at both ends. In the linear run, parsing and indexing that log took 1.659 ms. Creating the subsequent flat row histories took 0.352 ms versus 0.542 ms for persistent cursors. With 13 switches to earlier branches, the latest-only receiver needed 175 appended records over the batch. The archive needed 96. Its timing includes looking up each base using the transmitted digest and retaining all distinct versions.

The flat control compares tuples of encoded rows, sends an eight-byte retained count and appends changed rows to a mutable byte buffer. It checks boundaries and skips JSON validation and content digests. Its restoration includes loading the initial buffer, 0.028 ms on the linear case. JLD1 starts with the indexed root and restores cursors. Restoring and also dumping every complete linear log took 2.064 ms with previous-version patches. In the branching case it took 2.482 ms from previous and 2.020 ms from parent. zlib uses already joined snapshots for encoding and produces complete bytes on decompression.

Known appends assume the sender already has each new serialized row. A singleton join can return the same object. This is dispatch overhead. The two continuous streams use level 1, a sync flush after each change and a final trailer. They require frame boundaries and reliable ordering outside the codec. Only the JLD1 stream checks the selected base and result at every step.

### Inferring edits from flat documents

[byte_delta.py](byte_delta.py) includes base hashing and any index construction in the timed calls. One splice stores the unchanged edge lengths and raw middle without integrity checks. The base dictionary control gives zlib the previous version's last 32 KiB. The aligned control uses independent level-1 streams with corresponding 16 KiB blocks as dictionaries, plus four bytes per compressed block for its length.

| 16 changes | Raw targets | One splice | zlib 1 | zlib with base | Aligned zlib | BDL1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One site | 1,056,253 | 1,702 | 152,452 | 145,688 | 25,448 | 2,058 |
| Four sites | 1,049,584 | 709,601 | 151,217 | 144,158 | 25,869 | 2,726 |
| Unrelated bytes | 1,048,576 | 1,048,704 | 1,048,992 | 1,049,056 | 1,049,792 | 1,049,360 |

For four sites the byte codec took 1.812 ms to encode and 1.161 ms to restore. Aligned zlib took 2.677 and 0.576 ms. One splice took 0.146 and 0.043 ms but carried most of the document. One splice won on the one-site workload. The synthetic trace includes five unchanged transitions in the one-site case and two in the four-site case. Unrelated files gained nothing from any of these encodings.

### Applying known writes

[bench_paged.py](bench_paged.py) uses a fixed one-MiB snapshot and 16 successive batches of four 16-byte writes, one in each quarter. Every payload byte changes. All methods create an immutable version after each batch. The three controls exploit aligned fixed-width edits, 32-bit offsets and external framing. The flat index retains page bytes and SHA-256 hashes in tuples. It updates the four touched pages and hashes the complete list of page hashes. PGD1 handles arbitrary ordered writes and 64-bit offsets, includes CRC-32 and uses tree hashes.

| Method | Patch bytes | Initial setup, ms | Update and encode, ms | Restore, ms |
| --- | ---: | ---: | ---: | ---: |
| Known writes, unchecked | 1,280 | — | 0.733 | 0.686 |
| Whole snapshot SHA-256 | 2,304 | 0.585 | 10.164 | 10.088 |
| Flat page index | 2,304 | 1.069 | 0.404 | 0.397 |
| Paged tree | 2,944 | 0.869 | 0.656 | 0.621 |

The flat page index was fastest at one MiB. The two page-based methods return indexed state. The other controls return whole bytes. PGD1 restore plus materializing all 16 versions took 1.719 ms. Tree updates avoid copying the complete tuple of page references as state grows. Use `--page-mib 4` to compare a larger input. The crossover depends on the host and the write pattern. Both indexes require an initial scan and extra memory.

### Equality

The final comparison alternates equal and unequal same-length forks of one 65,604-byte log. Across 512 comparisons the shared cursors took 0.114 ms, prehashed bytes with a full equality check on matches took 0.803 ms and direct byte comparison took 1.210 ms. This excludes construction of the representations. The last record is the only possible mismatch here. Equal independently loaded copies still require a linear scan.

## Test coverage

[check.py](check.py) runs the independent flat-log, page and wire checks, branch reconstruction, deep prefix selection, malformed inputs, size limits, patch mutations, binary block moves, random edits, Unicode replay, file helpers and benchmark controls. Tests compare `transact` with a full comparison and an independent byte-by-byte reference. [audit_version_log.py](audit_version_log.py) separately checks the pointer counts and fork identities. All data is generated from the given seed or constructed inside the tests.
