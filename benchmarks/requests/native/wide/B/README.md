# Short read lists and packed blocks

This variant of the [checked C engine](../../masked/queries.c) implements
`make(initial, count, compute)`, `apply(edits, requests)` and `clear()`.
It keeps the [nested query contract](../../../../../docs/nested.md), including
strict scalar types, complete batch validation, decreasing child IDs and a
maximum path of 24 questions. Use a deterministic `compute(q, read, ask)`
that calls `read(i)` for current inputs and `ask(p)` for smaller questions.
Every answer sees all accepted edits. A rejected batch changes nothing.
An escaping computation error leaves the edits in place and drops the cache.

## How reuse works

A question starts with space for six 32-bit input indices. A read appends
one index. A cached or freshly evaluated child contributes all the inputs
it used. Repeated indices can use several places. Overflow or a larger
index switches the current evaluation to 64-bit masks, one word per block
of 64 inputs. A temporary array per active depth supports direct indexing.
Finishing an evaluation copies and clears only its nonempty words. A change
of branch replaces the whole trace even when the result stays equal.

Each batch that changes any input advances an epoch while the cache is
open. Short lists check each input's last edit directly. Each block records
its two most recent edit epochs and the bits changed in the latest one.
Validation skips blocks unchanged since the saved answer. If a block
changed in just one epoch, intersecting its edit mask with the saved read
mask is enough. If it changed in several epochs and the latest edits miss,
validation also checks the individual bit timestamps. A 64-bit summary of
changed blocks can rule out any overlap for a one-epoch gap. A summary
collision only costs a check.

A one-byte block index represents 16,384 inputs exactly. On wider tables
the mask path maps both reads and edits to `(i ^ (i >> 14)) & 16383`.
A collision can cause extra evaluation. Every actual write to a dependency
still reaches its recorded bit. Thus a reused answer has the same observed
inputs, which force the same branches for a deterministic computation.
Empty requests commit edits. On counter overflow the cache resets.

## Costs and limits

The first nonempty request reserves the question table and edit clocks.
On LP64 each question takes 64 bytes including space for two mask words.
More words use a reusable allocation of nine bytes per reserved word,
growing in powers of two up to 2,304 extra bytes per question. The largest
capacity stays until cache reset or destruction. There is one 64-bit clock
per input, plus 16,384 folded clocks only for wider tables. Scratch space
is bounded by 24 accumulators of at most 256 words each, plus their block
indices and counters. The engine retains at most one answer per question.

A direct read costs constant work after promotion. Combining a child takes
work proportional to its stored list or occupied blocks. Broad, scattered
dependencies can make copies and validation expensive. A cheap computation
or frequent changes to selected inputs can favor a fresh calculation.

## Build and check

From this folder, use GIL-enabled CPython 3.10+ on macOS or Linux with
its headers, a C11 compiler and a filesystem supporting hard links.
Use a trusted local toolchain and a fresh build directory.

```sh
work=$(mktemp -d)
cp queries.c ../../masked/build.py "$work/"
binary=$(python3 -I -B -S "$work/build.py" "$work/out")
python3 -I -B -S -bb -X dev check.py "$binary"
python3 -I -B -S -bb -X dev ../../masked/check.py --module "$binary"
python3 -I -B -S -bb -X dev ../../audit/check.py --module "$binary"
```

The local checker compares 82 frames with fresh recursion and exercises
folding, recovery and all 256 blocks. In one diagnostic, 15 successive
edits spaced 1,024 inputs apart left three unrelated questions at one call
each. A fourth question reading all 256 blocks ran 16 times including its
first call. These counts check invalidation precision. They do not measure
elapsed time.
