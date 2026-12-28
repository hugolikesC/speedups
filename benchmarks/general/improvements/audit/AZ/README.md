# Equal slices at different output positions

The reviewed implementation shares replies with identical transformed
endpoints. All 3,886 tested batches agreed with both direct execution and
an independent byte-by-byte reference. The main limit found here is the
cost of copying equal replies whose endpoints differ. A periodic output
can make that cost quadratic in the number of requests even when the
transformed source grows linearly.

## Reproducing the limit

Take a 64-byte tile and encode each copy using two codebook entries. Vary
the split between the entries, insert a discarded tag and sometimes add
another discarded byte. Each source record has a different encoding.
Every record expands to exactly the same tile.

For d requests, concatenate 2d − 1 such records. Request d records at
each of the first d starts, in reverse order. The windows overlap in one
connected group. The packed output has 64(2d − 1) bytes. The projected
endpoints differ for every request, so the method creates d interior
slices of 64d bytes each. All have the same content.

The table sums the lengths of distinct live reply objects, counting a
shared object once by identity. The tests compare values independently
of object identity. These counts exclude the packed buffer, indices,
temporary allocations and the tuple of references.

| Case | Requests | Reviewed method | Period check |
| --- | ---: | ---: | ---: |
| Repeated tile | 12 | 9,216 bytes | 768 bytes |
| Repeated tile | 48 | 147,456 bytes | 3,072 bytes |
| Repeated tile | 96 | 589,824 bytes | 6,144 bytes |
| One changed byte | 96 | 589,824 bytes | 589,824 bytes |
| Alternating case converted to uppercase | 48 | 36,864 bytes | 768 bytes |

For the adverse case, change one byte of record d, counting from zero.
The first request in source order excludes that record. Each subsequent
window contains the defect at a different offset. All answers now differ
despite unchanged endpoints, lengths and almost identical content.
Assuming reuse from spacing alone would give incorrect answers.

## A possible extension

The audit implements `phase_slices` for groups already packed into bytes.
It takes projected byte offsets. Among consecutive distinct starts for
each width, try the smallest positive gap p as a candidate period. Attempt
verification only if at least two periods fit and the sum of widths beyond
the first occurrence of each width reaches the size of the buffer.
That sum bounds how many slice bytes sharing by width could save.

Verify that the suffix beginning at p equals the prefix of the same
length. A memory view lets the comparison use the existing bytes. Success
proves that every pair of valid positions p apart has equal values.
Iterating this equality proves that equal-length slices starting at the
same residue modulo p match byte for byte, even with an incomplete final
tile. Cache by residue and length. A failed check preserves exact endpoint
sharing. The prototype tests one candidate, so a smaller unrelated gap
can hide a real period.

For D distinct projected intervals in a buffer of B bytes, the standalone
prototype adds O(D log D) sorting, O(D) expected dictionary work and up
to B bytes of comparison. An integrated implementation could reuse the
existing start order and keep the candidate search linear. The reply
cache can require O(D) entries across different starts. A late defect can
incur almost the full comparison with no saved copies. Packing solely for
this check can also erase the benefit of joining a few cells directly.
The original method remains useful for nonperiodic data with deleted
margins. These counts establish no elapsed-time advantage.

This test also applies to overlapping page requests for a renderer that
produces repeated background tiles after palette lookup. It requires
immutable replies and a common transformed coordinate system. Absolute
event indices generally differ across repeated signal periods.

## Audit coverage

Run `audit.py` using Python 3.10 or later with the reviewed `trial.py` and
`improved.py` as the two positional arguments in that order.

* Exhaust all three-symbol source strings of length three and every
  ordered pair of legal windows. Include empty sources and empty batches.
* Exhaust all five-sample binary signals and all subsets of singleton
  requests. Exercise separated strips, true predecessors, artificial seams,
  threshold extremes and the sparse event boundary.
* Cross both variable-output planning cutoffs and the fixed-width lane
  boundaries. Include void records, signed quantities, large totals,
  repeated right endpoints, different color channels and short text paths.
* Compare complete replies, nested types and order. Recheck all 7,772
  retained replies after subsequent calls. Separately test the prototype
  on 471 small projections, including binary strings through length seven
  and one-byte changes at every position in several partial tiles.
