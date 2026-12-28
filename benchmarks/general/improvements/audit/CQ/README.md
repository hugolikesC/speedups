# A changed input can leave the entire preview unchanged

The proposed converter collects changed records from a sequence of pages,
converts them in one batch and replays the resulting patches. Even one
changed record causes replay to freeze another complete output. This matters
when several inputs map to one output. A delivery moves one unit from
inbound to on-hand stock. Total supply stays fixed, so the required order
quantity stays fixed too. This holds even for a product with a shortage.

## Differential checks

Run `python3 -B audit.py` with the inspected original module and proposed
module as the two arguments, in order. The scalar reference reads individual
bytes, assembles minute values by place value and formats the decimal time
fields directly. It never plans edits or packs lanes together. The audit
compares the reference with direct conversion, the proposed conversion and
a separate replay experiment. It checks plain tuple and bytes types, every
byte in order and all retained replies after later calls.

The checks passed on 20 synthetic batches containing 20,453 snapshots per
method. The following tests target distinct ways a repair can go wrong.

* For each operation, three record values generate all 13 pages of length
  zero through two. A single stream contains all 2,197 ordered three-page
  histories. These include zero extensions, repeated pages, reversals and
  insertions with matching bytes on both sides.
* Changes start at every byte position within a record, with gaps of 62,
  63, 64, 65, 127, 128 or 129 zero bytes in the difference. Other pages
  straddle the 128-byte span cutoff. Insertions and deletions exercise
  alignment and replay across changes of size.
* Arithmetic checks cover every minute, every possible sum of stock and
  inbound with boundary targets, and every red value at the four extremes
  of green and blue. Reversal and odd lengths exercise lane boundaries.

## Reuse the last immutable answer

The experiment calls the submitted collector and packed converters unchanged.
Its own replay first checks whether each equal-length replacement matches
the corresponding old output bytes. It advances the batch cursor even on
a match. It writes only unequal patches and freezes the working buffer only
when needed. Whole-page edits can also compare directly against the upcoming
converted range before copying it. Length changes always require a new result.

This is exact because a multiple-range edit uses disjoint fixed offsets.
Every tested range still refers to the corresponding bytes of the old
immutable answer. A resize has just one replacement range. The bytes outside
those ranges already agree by the collector's contract. If all replacements
match, returning the prior object satisfies the full output contract.
The working buffer stays private, so further writes preserve old replies.

## Where the extra check pays for itself in storage

All inputs in each row below are distinct. Retained bytes count the length
of each distinct live inner bytes object once, using object identity. They
exclude input pages, tuple slots, object headers, working buffers and the
packed batch. The comparison column sums the lengths of candidate ranges.
It does not measure machine reads or elapsed time.

| Stream | Pages | Records converted | Comparison bytes | Equal adjacent outputs | Submitted retained bytes | Revised retained bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Deliveries | 97 | 2,144 | 96 | 96 | 198,656 | 2,048 |
| Mixed deliveries | 97 | 2,144 | 96 | 84 | 198,656 | 26,624 |
| Palette | 33 | 1,089 | 64 | 32 | 33,825 | 1,025 |
| Mixed palette | 33 | 1,089 | 64 | 24 | 33,825 | 9,225 |
| Last byte changes | 33 | 67,584 | 65,536 | 0 | 67,584 | 67,584 |

The delivery stream visits 96 different records on a 2,048-record page.
Every eighth edit in the mixed version adds a unit without reducing inbound
stock, reducing a positive deficit. The palette test changes two distant
colors per edit on a 1,025-record page. Raising red by 29 and lowering blue
by 77 preserves the weighted sum because the respective weights are 77
and 29. Every fourth mixed edit also raises one green channel by eight.
That tests a replay step with one unchanged and one changed output range.

For S distinct consecutive inputs of output size B with identical answers,
replay can keep B payload bytes plus S references instead of S times B
payload bytes. This does not remove input scans or whole-batch temporary
storage. It can also help threshold alarms or rounded display values where
many readings share a displayed state.

The last test changes stock and inbound throughout each page. Only the last
output byte differs. Full-page comparisons face a long equal prefix and
prevent no copies. An implementation could restrict comparisons to short
patches for many-to-one conversions. Valid minute formatting is injective,
so a genuine input change there always changes the answer. The experiment
uses the same comparison rule throughout to expose this cost. Passing
these finite checks gives no guarantee for every possible page history.
