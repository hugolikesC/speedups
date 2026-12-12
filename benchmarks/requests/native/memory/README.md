# Tracing memory in nested queries

How many bytes does a checked query engine keep between batches? This probe compares the Python `NestedQueries` class with the native direct and masked engines. It records **live and peak traced allocations** on small synthetic problems. It takes no timings.

## Run

From the checkout root, use one GIL-enabled CPython 3.10+ interpreter on macOS or Linux, with matching headers and a C11 compiler.

```sh
lab=benchmarks/requests/native
tmp=$(mktemp -d)
direct=$(python3 -I -B -S "$lab/direct/build.py" "$tmp/direct")
masked=$(python3 -I -B -S "$lab/masked/build.py" "$tmp/masked")
python3 -I -B -S "$lab/memory/probe.py" --direct "$direct" --masked "$masked" > "$tmp/memory.json"
python3 -I -B -S "$lab/memory/check.py" "$tmp/memory.json"
```

Pass only trusted, locally built extensions. The probe loads each `_fastqueries` in its own isolated child process and runs Python in a third. Use `--root DIR` to point at a checkout when running the probe elsewhere. Add `--quick` for a separate smoke design with 512 questions, widths 64 and 1,024, and 32 or 128 roots. The checker accepts multiple saved records and needs only Python. It verifies the JSON digest, design, answer hashes, checkpoints, peak bounds and selected allocation counts. Replay cannot authenticate a record or prove which sources produced a binary. Both source and library SHA-256 digests appear in the output.

## What varies

The full design has 8,192 possible questions arranged as 2,048 independent chains of four. A batch asks for 32 or all 2,048 roots, visiting 128 or 8,192 questions on a fresh engine. We divide the roots into equal bins of size `s` and take position `r % s` from bin `r`. This avoids making every sparse chain use the same four cells at width 64.

Each method gets all 16 combinations of root count, input width (64, 256, 1,024 or 4,096) and payload. Inputs start at one million plus their index. At layer `j` from zero to three, chain `i` reads input `(37*i + 17*j) % width` and takes the maximum with its child, if any. The borrowed variant returns this existing integer. The computed variant adds one at each layer, creating a larger integer outside the small-integer cache. The edit sets input zero to five million. Every nonempty request set includes chain zero, so this changes at least one answer. There are no cross-chain child hits or application data here.

## Reading the record

In `nested-memory-v1`, `methods[method].trials` contains one row per combination. Before each trace a separate pass checks exact answers and types, old replies, and immediate weak-reference expiry of an acyclic engine after its last owner drops it. The probe prepares inputs, callback, requests, edits, reference outputs and numeric sample arrays before tracing. It disables automatic cyclic collection in the worker and collects explicitly before starting `tracemalloc.start(1)` for each fresh instance.

| `current_bytes` key | Point sampled |
|---|---|
| `baseline`, `constructed` | Trace start and engine creation |
| `first_with_reply`, `first_live` | First reply held, then dropped |
| `edit_only` | One edit committed with no requests |
| `refreshed` | Same requests after the edit, reply dropped |
| `cleared`, `rebuilt` | Immediately after `clear()`, then after requesting the edited values again and dropping the reply |
| `released`, `after_gc` | Last engine reference dropped, then full cyclic collection |

Read `first_live` for storage retained after one batch. Compare it with `constructed` for lazy allocation and with `cleared` for storage reclaimed. Inputs stay current after a clear. The direct engine discards all answers on a real edit. The tracking engines may retain stale values for later checks. The cumulative peaks run from trace start through the first held reply and through instance release respectively. `reply_sizeof` is a shallow size for the equal-length reference tuple. None of the byte values subtracts a control run.

## Which allocations appear

For every width, `methods[method].blocks` reports a separate sparse borrowed run per checkpoint. A single-frame snapshot counts domain-zero blocks of selected sizes attributed to the Python engine source or, for C allocations, its Python caller here. The first live checkpoint has already dropped its reply. The released checkpoint drops a populated engine directly. No snapshot is taken during a trial above.

* Direct reserves an input pointer array plus one answer pointer, one live index and one height byte per possible question. It retains these arrays on clear.
* Masked first copies input pointers. The first nonempty batch reserves a table with a header and `w` 64-bit words per possible question, plus 64 timestamps per word. Here `w = min(16, ceil(width / 64))`. The header uses the native layout of two pointers, a 64-bit stamp and an unsigned height, padded to word alignment. Clear frees the table and timestamps.
* Python starts with the input list, three question-length pointer arrays and a height bytearray. Its masks, input bits, groups and other objects also contribute to the main totals. Clear keeps the current input list. The expected height backing size uses the difference between populated and empty bytearray sizes, accounting for the extra header observed on CPython 3.15.

The checker looks for at least the expected multiplicity at each size and a drop in large blocks (4,096 bytes or more) on clear or release as appropriate. Equal sizes can coincide. This is evidence of allocator visibility, with no object identity or exhaustive attribution.

**Limits.** Tracing includes fresh Python objects, allocations through CPython's traced memory APIs, temporary replies, and some bookkeeping. It excludes earlier allocations, native stack scratch, arbitrary untracked system allocations, mapped libraries and most tracing overhead. Allocator arenas, free lists, interpreter caches and lazily touched pages can separate these values from actual resident memory. A residual after release alone does not establish a leak. These runs measure one deterministic pattern on warmed interpreters. Other workloads, builds or interpreter versions may differ.
