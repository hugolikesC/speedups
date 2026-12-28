# Recognizing alignment in packed record filters

A filter can retain every fifth record even when the retained values are
all different. A scanner that only groups adjacent matches sees hundreds
of separate runs. Verifying the spacing lets a consumer copy one strided
view or enumerate the matching positions with a range. This is useful in
interleaved telemetry, for example when extracting one instrument from a
multiplexed stream. A lost frame can break the spacing, so the filter must
check the actual decisions.

## Contract

Call `improved((operation, data, low, high))` with complete records in
immutable bytes and inclusive integer bounds from 0 to 255. All offsets
and sample indices start at zero.

| Operation | Decision byte | Reply |
| --- | --- | --- |
| clear | Offset 3 of each four-byte RGBA pixel | Bytes with all four channels of each match zeroed |
| orders | Offset 4 of each eight-byte line | Matching lines as bytes in input order, retaining duplicates |
| cycles | Offset 0 of each two-byte sample | Tuple of maximal matching intervals as (start, exclusive stop, sum of bytes at offset 1) |

## Decisions and proof

The original run-count method projects the decision column, maps the
range to flags and counts transitions across the whole input. The rival
bounded fragmentation probe samples up to 512 leading decisions for
pixels and orders. This implementation also uses column translation,
byte searches, contiguous copies and native-word compression. It changes
when to inspect fragmentation and what regularity to look for.

The flag 255 denotes a live record. A live pixel survives clearing, a
live order is emitted and a live sample contributes to a cycle. Zero
means inactive. A full-domain predicate skips column extraction. Otherwise
the implementation builds the table and flags inside the call.

Two byte searches delimit a live run. Long runs go directly to their
consumer. A short run can trigger a local inspection of at most 4,096
flags. The next inspection starts at or beyond the end of that window,
including after a failed test. Pixels and orders use short-run cutoffs
of 32 and 8 respectively and skip inspection with fewer than 64 records
left. Cycles test for regular spacing only on singleton runs.

Suppose the first live record at index a is a singleton and the next
live record is at a + d. The first d flags consist of one live flag
followed by d − 1 zeros, where d is at least two. The method compares
at least four periods and verifies every complete period it will consume
by exact byte equality. Therefore the live indices in that region are
exactly a, a + d, a + 2d and so on. Every period ends in a zero, so
each live sample also forms a complete cycle. Any incomplete period is
left for the next search. A failed test discards no records.

This proof permits three standard operations.

* A strided view copies surviving pixels into the same positions of a
  zero-initialized result.
* A strided order view packs the lines in increasing position order.
* Two ranges and one strided energy slice supply the singleton triples.

When the test fails, the copy operations count live-to-inactive edges
within the window. Above one edge per 32 pixels or 8 orders they process
the whole window in bulk. Otherwise they keep copying live spans. These
heuristic thresholds affect cost only. Copy windows can split a live
run because copying at fixed offsets and concatenating successive pieces
both preserve the reply. Cycle searches preserve maximal intervals.

## Specialized bulk operations

**Pixels.** The rival expands each keep flag into four bytes for a packed
integer AND. Here one integer containing one mask byte per pixel is reused
on three separate color planes. The alpha byte is itself the decision
field, so a second translation table maps selected values to zero and
preserves the others. Matching byte positions in little-endian integers
line up independently, and fixed output lengths restore trailing zeros.
For m pixels the integer conversions cover 4m input and 3m output bytes,
compared with 8m input and 4m output bytes for the expanded mask. This
account excludes strided reads and writes, translation, allocation and
the final immutable copy. Three AND operations replace one.

**Orders.** Dense irregular windows use native unsigned words with
`itertools.compress`, as in both earlier implementations. Reading and
writing the same word type preserves every bit on either byte order.
Word paths check the native sizes and fall back to ordinary slices
when necessary.

**Energy.** A singleton reads one byte. For longer runs the low half of
the standard Adler-32 accumulator initialized to zero gives the byte sum
modulo 65,521. At most 256 bytes contribute to each call and
256 × 255 = 65,280. Thus the low half is the exact sum. Adding these
partial sums as Python integers also covers arbitrarily long runs.
Without the optional standard library zlib module the code uses ordinary
summation. Both paths must read all selected energies.

## Work and limits

With N records the general case takes O(N) work and O(N) storage,
including flags, output, and any lists of pieces or intervals. Lookahead
is disjoint across windows, with bounded temporary patterns. The stride
test can remove per-run Python work, while output bytes and interval
tuples still have to be produced. These are work counts only.

* In the five-channel check, 4,000 flags contain 800 isolated live
  records. A verified stride replaces 800 separate singleton sums and
  searches with one energy slice and two ranges feeding 800 triples.
* Another check has 2,048 live records, 2,048 inactive records, 4,096
  irregular flags and 2,048 live records. The opening probe in the rival
  sees no transitions. Its order path copies 1,538 runs. The local
  method takes two long slices and compresses just the middle 4,096
  records. The full run-count method compresses all 10,240 records.
* The sparse unequal-gap check alternates gaps of 96 and 127 zeros
  over 9,000 records. The order path counts edges over 8,867 flags,
  fails the stride tests and still copies all 80 runs. The rival inspects
  only 512 flags before its run loop. This is a likely loss. A window
  can also straddle two regimes, and a late pattern mismatch can waste
  most of a verification pass.

Ordinary long order runs already suit the rival's byte searches. There
is no asymptotic gain on those inputs. Zero-initializing a nearly
unchanged image and copying almost all of it can also be expensive.

## Verification

Run `check.py` with the original and rival Python files as its two
arguments. Each full reply is checked against an independent row-wise
oracle, including exact nested types. The checks cover seeds 1 and 2,
all decision strings of length zero through six, both byte extremes,
duplicate and high-bit records, broken periodicity, changes of regime,
window boundaries, maximum-energy chunks and saved answers. In the two
generated cycle cases the 3,208 and 2,142 selected energies fit in 32
and 21 bounded reductions respectively.
