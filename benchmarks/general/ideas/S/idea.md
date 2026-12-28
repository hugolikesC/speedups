# Convert a shared source once, then rebuild only the pages that change

When many positions share a small catalog, move the calculation before the
expansion. Store the result of the entire pipeline in one lookup table per
output field. Keep one bit per **source ID and page** to say where the
results occur. The bits tell us exactly which output pages to replace.
The original IDs tell us how to fill them, so the index needs no offsets
within a page.

In three synthetic pipelines this materialized **211,840 bytes of new
output across 72 update batches**, compared with 995,328 for a packed implementation
that also converts each updated source just once. A second, more selective
control matched the output volume with a larger index and a writable copy
of every output. These are data movement counts. Elapsed time was not tested.

## Contract and use

Run `python3 -B experiment.py` for the comparison. Add `--details` for
all counters. Run `python3 -B check.py` for independent checks.
Python 3.10+ and the standard library suffice.

```python
from experiment import View

pages = (bytes([0, 1, 0]), bytes([1, 1]))
sources = (b"17", b"31")
steps = (lambda raw: (int(raw),), lambda x: (x, x // 10))
view = View(pages, sources, steps, 2, mode="indexed")
prior = view.value()
current = view.apply({0: b"18"})
assert current[0] == (bytes([18, 31, 18]), bytes([31, 31]))
assert prior[0][0][0] == 17 and prior[1] is current[1]
```

The layout is a fixed tuple of byte strings with one source ID per
position. Page lengths may differ. IDs index a fixed tuple of at most 256
source records, each a byte string. A nonempty sequence of deterministic,
side-effect-free stages first decodes a record, then consumes each preceding
tuple as positional arguments. The final tuple holds one integer in
0–255 per output field. Every occurrence of an ID must use the same
pipeline result. Inputs are assumed valid.

`apply` takes a dictionary of complete replacements of existing records.
Each batch is atomic. Both methods return the entire ordered snapshot
as a tuple of fields, each a tuple of immutable page bytes. Saved snapshots
remain valid. Callers supply the IDs and authoritative updates. Assigning
IDs to raw rows would require a separate grouping pass. Without the update
feed, finding changes adds a source comparison pass. Reordering or changing
the ID layout requires rebuilding the index.

## Why it works

For each source `k`, the index marks exactly those pages containing `k`.
When the old and new values of field `j` differ, OR this mask into the
pending pages for `j`. A marked page contains at least one position with
a changed value. No other key can overwrite that position. Conversely,
a changed position witnesses a marked key. Therefore the affected set is
exact even if different records produce the same output byte.

After all conversions, `ids.translate(table)` substitutes one byte for
each ID in place order. There is one call per affected field and page.
All other page objects survive. Unused IDs need no computation because
the layout is fixed.

The ingredients are familiar from indexed color palettes, dictionary
encoding and late materialization in column stores, bitmap inverted indexes,
and incremental view maintenance. The experiment combines these ideas
for immutable paged outputs without claiming novelty.

## Comparisons

- `rows` runs all stages per position, fusing the stages for each row.
- `packed` converts by source, then translates every page of a field if
  any of its source values changed.
- `posted` groups offsets by source and page using the smallest of 1, 2
  or 8 byte array entries that fits these pages. It patches a persistent
  bytearray for each affected output page and freezes that page once.
- `indexed` uses the page masks and translates the original ID bytes
  directly to each new immutable output page.
- `auto` selects a method using only the initial layout, as described below.

All three main cases use 128 sources, 32 pages of 128 positions, eight
stages and four output fields. The initial snapshot is followed by 24
batches replacing 30 of 3,072 possible source slots across those batches.
The fixtures use seed 1. Each method produced identical full snapshots.

- **Ink** transforms hexadecimal palette colors through black extraction,
  tone gain, a total ink cap and quantization to four printing plates.
- **Box** decodes a product's dimensions and mass, adds padding, computes
  size and weight classes and emits four packing attributes. A few products
  on each page come from outside its usual range.
- **Shift** decodes roster templates, applies a fixed minute offset, rounds
  to quarter hours and reports start, end, paid slots and packed flags.
  Four templates recur across many pages and receive deliberate edits.

These rules are illustrative. The source records and the ordering are
synthetic. Preserving all results means delivering 409,600 logical bytes
per case including setup.

| Case | Pages emitted, packed → indexed | Edit output bytes, packed → indexed | Indexed setup writes | Indexed edit writes |
| --- | ---: | ---: | ---: | ---: |
| Ink | 2,912 → 364 | 372,736 → 46,592 | 19,455 | 46,825 |
| Box | 1,920 → 473 | 245,760 → 60,544 | 19,889 | 60,734 |
| Shift | 2,944 → 818 | 376,832 → 104,704 | 19,566 | 104,937 |

The page counts include each output field separately over all updates. `posted`
emits precisely the same affected pages as `indexed`. On each main case
the three source-based methods use 128 setup decodes and 30 update decodes
versus 4,096 and 98,304 with `rows`. This gives 1,264 versus 819,200
stage results for these particular decompositions. A hand-fused scalar
function could also eliminate some intermediate tuples.

| Explicit buffer writes, setup plus edits | Rows | Packed | Posted | Indexed |
| --- | ---: | ---: | ---: | ---: |
| Ink | 409,600 | 390,769 | 88,844 | 66,280 |
| Box | 409,600 | 263,750 | 101,257 | 80,623 |
| Shift | 409,600 | 394,865 | 150,944 | 124,503 |
| Total | 1,228,800 | 1,049,384 | 341,045 | 271,406 |

## Accounting and limits

`buffer_writes` sums five explicit byte payloads. `output` counts bytes
emitted, excluding an ID object returned unchanged by translation. `table`
counts zeroing and filling the 256-byte tables plus changed entries.
`index_bytes` counts clearing packed masks and updating one byte per
distinct ID and page, or appending offset data in the posting lists.
`mask_copy` counts the short slices copied before integer conversion.
`staging` counts creating the mutable mirrors and writing changed cells.
This measure excludes allocator overhead, internal interpreter copies,
metadata, reference traffic and CPU cost. It cannot establish physical
memory traffic.

The detailed counters expose other work separately. `index_reads` counts ID
visits to discover membership, `groups` the distinct ID-page pairs, `mask_ors`
the mask updates and `compares` the field comparisons. `translations` counts
positions passed to translation and `address_reads` the offset bytes consumed
by scatter. `refs` counts tuple slots in newly published snapshots. Even a
single page replacement requires a new tuple of page references for its
field. `decodes` and `input_bytes` count source records and their byte lengths.
`stage_results` counts calls returning tuples, not heap allocations.

For `K` IDs, `P` pages and `L` fields, the packed index retains
`K × ceil(P/8)` bytes plus `256L` table bytes. The main cases use 512
and 1,024 bytes respectively, alongside the IDs, output and references.
`posted` instead retains 4,096 offset bytes and 16,384 mirror bytes
alongside its tables and output, plus a dictionary entry and array per
group. Across the three main update streams it reads 13,709 offsets and
rewrites 13,709 cells before freezing pages.

Building the index visits every ID and uses one temporary set of at most
256 IDs at a time. For each source lookup it copies and decodes
`ceil(P/8)` bytes. Each changed field needs one mask OR. Walking marked
bits also uses integer operations whose cost grows with mask width.
For an exact break-even rule in buffer writes, suppose all IDs occur and
each translation produces fresh bytes. Let `q = ceil(P/8)`, `G` count
distinct ID-page pairs and `U` count source replacements. The extra
writes for the index and its slices are `2Kq + G + Uq`. Against `packed`,
skipped output bytes must exceed that sum. For ink the savings are
326,144 edit output bytes at a cost of 1,535 setup bytes and 120 edit mask
bytes. Against `posted`, compare the same sum with its address bytes,
initial mirror bytes and changed-cell writes. A timing decision also needs
the costs of membership discovery, integer operations and translation
relative to scatter and copying on the host.

`auto` uses rows when there are fewer positions than catalog entries, and
packed translation for a single remaining page. Otherwise it tests whether
the first and last pages both contain every ID, stopping on the first miss.
It reuses any sampled sets when it builds the index. In the fully mixed
ink control, the same updates require 372,736 edit output bytes with either
layout. The probe reads 256 IDs and avoids the index. With only the two
end pages mixed, the same probe chooses poorly, emitting 372,736 bytes
instead of 68,224. The eight-position cold box control needs only eight
direct decodes and 32 output bytes. A full packed table decodes 128 records.

This method loses its advantage on highly mixed pages or when the consumer
flattens every snapshot into fresh arrays. It is incorrect if a row's
answer depends on its position, its neighbors or hidden mutable settings
unless those dependencies are included in the source key and updates.
