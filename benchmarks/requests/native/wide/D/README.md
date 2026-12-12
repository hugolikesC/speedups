# Allocate answers as questions arrive

This checked C11 variant of [masked queries](../../masked/queries.c) keeps
the same [nested question contract](../../../../../docs/nested.md).
It suits a large question space where a batch may reach only a few IDs.
It needs GIL-enabled CPython 3.10+ on macOS or Linux and matching headers.

From this directory, build with the existing helper beside a private copy
of the source. Run the checks only on a trusted build of this variant.

```sh
work=$(mktemp -d)
cp ../../masked/build.py queries.c "$work/"
module=$(python3 -I -B -S "$work/build.py" "$work/out")
python3 -I -B -S -bb -X dev check.py "$module"
python3 -I -B -S -bb -X dev ../../masked/check.py --module "$module"
python3 -I -B -S -bb -X dev ../../audit/check.py --module "$module"
```

Use `make(initial, count, compute)` and `apply(edits, requests)`.
Each batch is validated before edits take effect. An escaping computation
error discards cached results and keeps the committed edits. Calling
`clear()` also preserves the inputs. The original constructor's count and
address-space checks still apply.

## How it works

Initially there is no question index. On demand a hash table maps full
question IDs to cells. It starts at eight slots and doubles before crossing
two-thirds occupancy. Whenever a direct pointer array would cost no more
than the proposed table, the engine chooses that array for the rest of the
cache's lifetime. This decision uses allocation sizes alone.

Cells occupy stable blocks of 1, 2, 4, 8, 16, 32 and then 64 entries each,
clipped to the remaining question count. A parent keeps its mask address
even when a child triggers a rebuild. Cached child height and transitive
read masks follow the original algorithm. After validation the request
scratch holds borrowed answers until tuple assembly, saving a second index
lookup. Reset visits only initialized cells, including unfinished ancestors.

## Storage and limits

On a typical 64-bit build a cell takes 24 bytes plus 8 per mask word.
With 16 words and many possible IDs, one reached question reserves 152
bytes for its cell, 16 for a block header and 128 for the index. That is
296 bytes of cache allocations, excluding the engine, inputs, callbacks,
scalar contents, request scratch and allocator overhead. Lane timestamps
add up to 8 KiB on the first effective edit with cached answers.

For `m` distinct reached IDs the steady index uses at most
`max(128, 48*m)` bytes. After doubling, the occupancy exceeds one third,
and direct addressing can only lower this byte cost. Both indexes exist
briefly during a rebuild. Blocks leave at most 63 spare cells. At full
density the direct pointer plus a cell matches the original per-question
size, with block headers extra.

These are allocation bounds. Sparse probes can cluster, dense lookups add
indirection, and folding inputs onto 1,024 bits can cause extra work.
The checks cover nested growth, probe wraparound, very high IDs, branch
changes, cancellation and release. No timing claim is made.
