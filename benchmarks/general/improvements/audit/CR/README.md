# When regular record offsets miss the bulk gather

A point cloud can store a 12-byte position in a 16-byte vertex. To display a coarse preview, take the odd vertices from 1 through 1023. All 512 requested fields lie exactly 32 bytes apart. A grid of 12-byte rows cannot express that stride. The verified run planner discards both regular windows and chooses dense unpacking.

The dense table extends through the largest requested vertex. It describes 1024 fields and produces 1024 field values per distinct frame before selecting the 512 needed. Reversing the order has the same cost. Moving every index forward by one makes the table size 1025, just above twice the request count. The fallback now slices the 512 requested fields instead. Nothing about the stride or number of outputs changed.

A second case reverses the winding of every triangle by visiting its vertices in order 0, 2, 1. Each 16-position window contains several changes of direction. The planner falls back to dense unpacking for all 768 fields even though three interleaved progressions describe the whole order.

## A possible additional path

The audit includes a separate experiment for explicit indices. It tries periods one through three, verifies each progression completely and declines when a late transposition breaks the pattern. A production version could try this after ordinary run planning fails, reusing any stride already verified.

For a period P and field width W, split output records by their position modulo P. Within one phase let A be the first source byte and D the signed byte stride. For byte j of the field, take the source slice starting at A + j with step D. Assign it to an output slice starting at phase × W + j with step P × W. At occurrence t this places source byte A + tD + j at output byte (phase + tP) × W + j. Every output byte has exactly one phase, occurrence and within-field position. A zero step repeats a byte. A negative stride reverses records and keeps each field's bytes in order. Counting occurrences separately for each phase handles an incomplete final triangle.

| Case | Requested fields | Predicted dense fields per distinct frame | Byte lane assignments per frame |
|---|---:|---:|---:|
| Odd vertices, forward or backward | 512 | 1024 | 12 |
| Reversed winding | 768 | 768 | 36 |
| Three 513-byte fields | 3 | 6 | 513 |

These counts follow from the source and generated layouts. An assignment can copy many bytes. For N requests the lane experiment stores at most three progression descriptions and checks O(N) indices. It still moves NW output bytes, allocates a writable buffer and converts it to immutable bytes. Strided memory access can also waste cache bandwidth. Wide fields and short requests can favor direct slicing. Even a successful lane plan offers no guarantee of an elapsed-time improvement.

The same issue arises when extracting RGB from alternating four-byte pixels or selecting fixed-width measurements from padded instrument records. Small field widths, a stable index order and multiple distinct frames make the extra verification easier to justify.

## Checks

Run `python3 -B audit.py trial.py improved.py` with two trusted, inspected files. A byte-by-byte reference checks exact tuple and bytes types, order, duplicates and complete contents from both implementations. All replies are checked again after the later jobs. The lane experiment is also checked against the reference whenever it accepts a mesh.

The small mesh cases enumerate every order of zero to four indices from three choices for six width and pitch pairs. Longer cases cover direction changes, partial trailing rows, offsets, adjacent swaps near 16- and 256-position boundaries, repeated frames, an extrapolation beyond the available bytes, and a late irregularity that should defeat a periodic proposal. The other layouts cover empty streams, repeated glyphs, single-byte and wider records, and every wrap point for rings of one through seven records. The checks cover bounded synthetic inputs and leave very large layouts and memory pressure untested.

Both implementations matched on 920 jobs, including 772 meshes. All 1840 retained tuples passed rechecking. The additional lane path matched on the 595 meshes for which it found a period.
