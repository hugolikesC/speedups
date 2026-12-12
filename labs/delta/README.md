# Exact deltas for versioned logs and documents

A warehouse can keep 96 versions of its stock log by saving each new entry and the prefix it follows. A document editor may only have the before and after files. These two inputs need different machinery.

| Input available | Use | Work avoided |
| --- | --- | --- |
| Original event objects and their parent versions | [version_log.py](version_log.py) | Serializing, rehashing, copying and scanning already shared log entries |
| Two arbitrary byte strings | [byte_delta.py](byte_delta.py) | Sending duplicate regions, including some that have moved |
| Two files | [delta_files.py](delta_files.py) | Writing a full snapshot for every small revision |
| Only new rows, an agreed base and a guaranteed append order | Ordinary append | All framing overhead when recovery checks are unnecessary |

Both codecs are standalone Python 3.10+ standard-library modules. They use immutable input snapshots. A patch needs its specified base. Keep a starting snapshot and the required intervening patches, or keep the base versions that later patches reference.

## Run locally

```sh
python3 check.py
python3 bench.py --rounds 5
python3 bench.py --rounds 5 --json
```

The checks and benchmark use deterministic synthetic data. They make no external calls. Run tests with assertions enabled. The benchmark measures batches on one process, verifies reconstruction before timing and reports medians after a warm-up. Use `--seed`, `--versions`, `--pairs` and `--size` to vary the workload. The last option sets the approximate starting document size in bytes. Choose modest sizes since the comparison retains complete snapshots too.

To work with two existing files, give each output a fresh path.

```sh
python3 delta_files.py pack old.bin revised.bin change.bdl
python3 delta_files.py apply old.bin change.bdl restored.bin
python3 delta_files.py compare revised.bin restored.bin
```

`compare` streams binary blocks and exits with 0 for equal or 1 for different. Input errors exit with 2. Packing and applying read files into memory. By default applying permits a result up to 64 MiB. Set `apply --max-bytes N` for a different output limit. This limit does not bound total process memory. Use `pack --log` only for snapshots in the exact JSON Lines format below. Independently read files have no shared history, so selecting the log format this way still scans both inputs.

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
```

Use one cursor per live version. Appending returns a new cursor and freezes the event's bytes. Mutating the source dictionary or the detached list from `items()` cannot change the stored event. `len(cursor)` counts records and `cursor.byte_size` counts encoded bytes. Use `equal` for exact content comparison. Use `is` for identity.

The representation is compact UTF-8 JSON with one object per line, one final LF per object and no byte order mark. The empty log is zero bytes. Object keys are strings and keep insertion order. Nested lists, dictionaries, strings, finite numbers, booleans and null are accepted. The encoder uses `ensure_ascii=False`, `allow_nan=False` and compact separators. `load` checks the original bytes against that representation. It rejects duplicate keys, alternative escapes, extra whitespace and incomplete records. Key order, Unicode composition, integer versus float and signed zero can all change encoded equality. For exact preservation of an existing file with other formatting, use the byte codec.

### How revision selection works

Each event stores its own encoded line, cumulative length, a chained SHA-256 digest and two references to older entries. One points to the parent. The second skips a block. When two adjacent blocks of equal length w precede a new event, it combines them into a block of length 2w+1. Otherwise the new block has length one. Choosing the skip link costs constant time per append.

Skip lengths have the form 2^r−1. Following skips from a tip gives increasing lengths, with a possible equal pair at the beginning. A prefix lookup skips whole blocks until the requested split lies in a block, then steps over its root and encounters two equal smaller blocks. At each lower level it can skip at most one whole sibling before descending again. Thus `prefix` takes O(log(n+1)) pointer steps on n events, with no copied records.

`shared` aligns two depths. At equal depth the jumps have the same length. If they land at different nodes, the fork must be farther back and the algorithm can take both jumps. Otherwise it takes one parent step on each side to avoid jumping past the fork. This gives a logarithmic shared-ancestor search. `common` additionally compares unshared bytes to handle independently rebuilt records. Different first events at the fork give a quick stop. When those first events match, the algorithm can scan the remaining unshared records to find the earliest mismatch. `equal` rejects mismatching metadata immediately and checks actual bytes up to a shared ancestor on a digest match.

The JLD1 frame uses four magic bytes, an unsigned big-endian 64-bit retained event count, 32 bytes each for the base and result digests, then the complete new lines. The initial digest is SHA-256 of the four magic bytes. Each step hashes the previous raw digest concatenated with the next encoded line including its LF. A pure truncation takes exactly 76 bytes. A normal append adds 76 bytes to the new records. A branch switch can resend its whole unshared suffix. If the receiver has saved the actual parent, diffing against it usually avoids that extra work. A missing or wrong parent raises an error.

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

The 49-byte header records the magic, mode, base and target byte lengths, the first 16 bytes of each SHA-256 digest and a CRC-32 over the header fields and body. Lengths and offsets are big-endian. Commands store a 31-bit positive length and a copy flag. A copy adds a 32-bit offset into the base. A literal adds its own bytes. The decoder checks command and copy bounds, complete input consumption, the resulting length and the target digest. Each document is limited to 2^31−1 bytes by this implementation.

Both formats detect accidental damage and wrong bases with their recorded digests. They provide no sender authentication. Treat inputs, storage and resource limits accordingly. The patch can disclose the changed content. The log keeps the histories reachable from all live cursors in memory. Dropping obsolete branch tips releases their unique tails when no other objects retain them.

## What the measurements mean

[bench.py](bench.py) reports total bytes over all transitions and milliseconds per batch. [WORKLOAD.md](WORKLOAD.md) describes the synthetic inventory records and how to replay the branches. The following example uses seed 7, Python 3.15.3, zlib 1.2.12 and five measured rounds. Sizes are reproducible for the same inputs and encoder. Timings depend on the host and load.

| 96 transitions from a 32,849-byte initial log | Linear bytes | Branching bytes |
| --- | ---: | ---: |
| Join pre-encoded rows into each full snapshot | 4,223,665 | 3,771,322 |
| zlib level 1 on full snapshots | 590,306 | 555,806 |
| JLD1 from the previous version | 28,232 | 43,456 |
| JLD1 from a retained parent | 28,232 | 27,846 |
| Append known rows without framing | 20,936 | Requires ordering and parent information |

The branching case includes 13 changes away from the most recent version. Figures exclude the one initial checkpoint available on both sides. In the linear run, joining previously encoded rows took 0.358 ms, compressing already joined snapshots took 13.731 ms and emitting previous-version patches took 0.130 ms. Building the flat row histories took 0.448 ms versus 0.669 ms for persistent logs. Parsing and indexing the initial checkpoint took 2.719 ms. Restoring the patches to cursors took 1.135 ms and restoring plus dumping every new snapshot took 2.715 ms. Full zlib decompression took 2.752 ms. Simple appends without framing took only 0.005 ms when the updates were already known. The largest savings come when the receiver can continue working directly on versions.

For documents the benchmark includes per-pair base hashing and index construction. The one-splice control keeps common edge lengths and the middle bytes, without integrity checks. The dictionary control uses the previous version's last 32 KiB as a zlib dictionary. The independent zlib control takes the entire target directly.

| 16 document changes | Raw targets | One splice | zlib level 1 | zlib with base | BDL1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| One edit site | 1,056,253 | 1,702 | 152,452 | 145,688 | 2,128 |
| Four edit sites | 1,049,584 | 709,601 | 151,217 | 144,158 | 5,420 |
| Unrelated binary inputs | 1,048,576 | 1,048,704 | 1,048,992 | 1,049,056 | 1,049,360 |

In the four-site example encoding took 2.067 ms for the byte codec, 0.159 ms for one splice, 4.045 ms for zlib and 5.230 ms with a dictionary. Decoding took 1.386 ms for the byte codec and 0.610 ms for zlib. One splice wins for isolated changes. Unrelated files gain nothing from these deltas.

The equality benchmark alternates equal and unequal same-length forks of one 65,604-byte log. Across 512 comparisons the shared cursors took 0.112 ms, prehashed bytes with a full equality check on matches took 0.589 ms and direct byte comparison took 1.198 ms. These timings exclude construction of the representations. The last record is the only possible mismatch here. Equal independently loaded copies still require a linear scan.

## Test coverage

[check.py](check.py) combines independent flat-log and wire checks, branch reconstruction, deep prefix selection, malformed inputs, size limits, every-byte patch mutation, binary block moves, random edits, exact Unicode replay, the file helpers and benchmark controls. The byte and log tests also run individually. All example data is generated in [workload.py](workload.py) or constructed in the tests.
