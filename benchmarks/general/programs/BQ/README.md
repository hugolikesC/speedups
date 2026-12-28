# Folding repeated interiors of dense byte frames

The input is `(operation, frames)`, where frames is a tuple of byte strings.
The result contains one immutable reply per frame, in order. Frames can
be empty. The caller supplies neither a period nor a compressed encoding.

| Operation | Input and complete reply |
| --- | --- |
| `motion` | Start at rest at position zero. Each byte adds its value minus 128 to velocity, then the new velocity to position. Return cumulative (velocity, position). |
| `palette` | Each byte is a palette index from 0 through 15. Return all 16 counts for this image strip, in index order. |
| `lines` | Each LF ends a line. Every other byte occupies one column. Return cumulative (LF count, current column, longest width so far), including unfinished lines. |

`cases(seed)` builds motor commands with ramps, bordered tiles, blank
dispatch forms and tiles with an overprinted mark. The last case changes
one interior pixel per strip and uses the same palette operation.

## Algorithms

`direct` streams through each byte once. `strong` uses native reductions
suited to each application. Motion uses sum and prefix accumulation,
the fixed palette uses 16 byte counts, and text uses split and line lengths.

`optimized` uses the same discovery rule for all operations. For frames
of at least 1024 bytes, leave 64 bytes at each end outside the search.
Find the first recurrence of the next 32 bytes within 512 positions,
requiring room for at least four copies. Its distance p is a candidate
width. Take as many full copies q as fit between the margins.

Compare the candidate region to itself shifted by p, using a contiguous
view and one native prefix comparison. Equality covers every pair at
distance p in that region, proving by induction that all q units match.
Reduce the left edge, one unit and the right edge including any remainder.
On any failed test use the strong reducer on the entire original frame.

- A motor unit starting at rest changes velocity by d and position by a.
  From velocity v, q copies add qd to velocity and
  `q*a + p*(q*v + d*q*(q-1)//2)` to position.
- Palette counts scale by q. The two edges can be counted together.
- For text with line breaks, include the incoming column plus the unit's
  first span, the last span plus the first at each internal seam, and
  all widths inside the unit. Without a break the column grows by qp.

For example, `optimized(("motion", (bytes((130, 127)) * 512,)))`
returns `((512, 263168),)`. Each pair adds one to velocity and advances
position by three plus twice the incoming velocity.

## Costs and limits

For n bytes, the prefix search covers at most 543 bytes and the proof
offers (q − 1)p pairs to the native comparison. No full-frame slice is
made for the proof. Success copies n − (q − 1)p bytes into the pieces,
at most 128 + 2p − 1. Palette counting also joins the two short edges.
Failure can pay for almost a second scan. A misleading first occurrence,
a longer period or excessive border width can hide real repetition.

All methods have linear worst-case work for fixed palette size. Splitting
text can allocate linear temporary space. Motion and palette reductions
need constant auxiliary storage apart from the bounded pieces and integer
bit lengths. Results take space proportional to the frame count. Each
call starts fresh. Exact per-tick output, clipping and different text
width rules would require different summaries.

## Replay

Run `python3 -B check.py` with CPython 3.10 or later. It compares all
ordered results against independent calculations, checks both seeds,
and exercises partial units, false candidates and boundary mutations.
Its reducer-byte count is the input length after factoring. It excludes
the detection work and does not multiply by a reducer's internal passes.
