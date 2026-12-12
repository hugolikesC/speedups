# One saved position speeds up local typing

Typing two notes into a 41,568-byte multilingual timetable took **0.838 ms** with a cursor, including the first Unicode category index and 166 edits. That was **1.75× as fast** as the best competing incremental method and **22.4× as fast** as an optimized full rebuild. Alternating between the same two notes changed the winner. The refreshed piece index took 1.629 ms and the cursor took 2.237 ms. Both histories insert 184 bytes, erase two typos and end with identical text.

## How the cursor works

Start with `Cursor.build(source)` and keep the result of each `cursor.replace(edit)`. Alongside the complete immutable `source` and `output`, the cursor remembers the input and output byte offsets just after the last insertion. A new keystroke there needs no count of earlier scalars. Copying the complete byte strings still costs time proportional to their lengths.

For other edits, the start, end and cursor have known output offsets. Let *x* and *y* be the byte distances from each cut to its nearest known position, and *d* the distance between cuts. Any two of those three spans suffice. Count both cuts independently, or locate one and count across the deleted interval to locate the other. Picking the two shortest minimizes the bytes counted among these choices.

## Five histories

Run `python3 -B challenge.py` in this directory. Times are milliseconds on CPython 3.15.0, macOS arm64. Each column is a separate median from five rounds with shuffled trial order. The first two timing columns separate setup from all later local edits. The remaining columns include setup.

| Method | Setup | Edits | Local | Alternating | 128 B | 2 KiB | Manifests |
|---|---:|---:|---:|---:|---:|---:|---:|
| `plain` | 1.330 | 216.257 | 217.587 | 218.380 | 0.093 | 0.329 | 6.432 |
| `direct` | 0.105 | 18.661 | 18.783 | 19.423 | 0.104 | 0.336 | 8.052 |
| `splice` | 0.117 | 2.176 | 2.294 | 2.201 | 0.174 | 0.194 | 8.038 |
| `index` | 0.296 | 1.284 | 1.580 | 1.788 | 0.450 | 0.465 | 8.328 |
| `refresh` | 0.299 | 1.168 | 1.467 | 1.629 | 0.388 | 0.453 | 8.375 |
| `cursor` | 0.118 | 0.711 | 0.838 | 2.237 | 0.232 | 0.248 | 8.213 |

All methods apply the supplied edits and assemble every complete output. `plain` rebuilds with the original classifier. `direct` rebuilds using a fresh line dictionary per call on mixed text of at least 128 bytes. ASCII digits all have category `Nd`, so mapping them to zero for lookup lets numbered lines share results. Each line feed contributes `Cc`. The retained text preserves every original digit.

All incremental methods use the same optimized classifier, including on individual pieces. `splice` and `index` use the existing edit APIs. Every 16 edits, `refresh` also checks whether piece count exceeds four times the minimum implied by the byte cap. If so, it runs `update(source(), lookahead=0)`. This reduced the final local count from 175 pieces to 18. A refresh can leave long matched pieces intact.

The ASCII controls move a marker 100 times, changing only two adjacent bytes per step. Both rebuilds use the ASCII fast path. Plain rebuilding won at 128 bytes and splicing won at 2 KiB. For ten complete manifests with fresh lot identifiers, dictionary construction added work and plain rebuilding won again.

Input generation and checks run outside the timer. All 16,380 timed versions are checked against the expected text and an independent scalar-by-scalar reference. Indexed inputs are flattened for this check. Separate tests exercise 150 cut combinations and two invalid edits. The [original measurements](SUMMARY.md) use a different document and the original classifier.

## A separate snapshot check

Swap `é×` to `×é` in five of 64 blocks. Just ten bytes differ each time. Depending on placement, `ScalarIndex.update` sends 4, 260 or 8,068 bytes to the worker. Four consecutive misses stop the interior search. Every output still matches. These are work counts, independent of timing.
