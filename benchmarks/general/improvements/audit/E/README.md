# Splitting a print range can change how often the text is scanned

A print service revises the number of instruction cards in a bundle.
Each card contains the same six paragraphs. A job-specific slip adds
one more paragraph. The requested output is the signed change in HTML
byte size, so measuring a card once and multiplying by its change in
quantity is exact.

## Same content, different work

The test builds eight revisions. For j from 0 through 3, one layout
has j cards and the other has 63 − j cards plus its own slip. The test
compares each pair in both directions with different slips. Every
paragraph fits the local limit of 2048 characters. Two encodings
describe exactly the same sequence of paragraphs in each layout.

* In the first, each card is one range from 0 up to 6. That gives 64
  old and new ranges combined. The method pairs sorted endpoints and
  processes spans of at most six paragraphs locally. It cancels the
  common copies. Every remaining copy goes into the text passed to the
  escaping length calculation.
* In the second, the first card of the larger layout is split at 3.
  Now there are 65 ranges. The method coalesces endpoint changes.
  The two changes at 3 sum to zero. One weighted card range and one
  slip range survive per request. The shared prefix measures the
  common range once across all eight requests.

The absolute differences in card counts sum to
2 × (63 + 61 + 59 + 57) = 480. The first encoding therefore presents
2888 paragraph occurrences to the length calculation, including eight
slips. The second presents 14. The six common paragraphs contain 8304
source characters and the eight slips contain 160 in total. That gives
3,986,080 characters in the first encoding and 8464 in the second.
These counts follow from the submitted control flow on the constructed
inputs. They exclude sorting, allocation, the five character-count
operations on each text and the cost of request construction. They
say nothing about elapsed time.

The local size bounds limit work per pair. They leave total repeated
work across the batch dependent on how a caller partitions the same
layout. Even a small layout can have a high copy count. A similar issue
arises when a drawing program estimates material for repeated small
shapes or a reporting engine assembles shared sections.

## A bounded alternative

The audit also checks a small implementation for short blocks. First
subtract old block frequencies from new ones. For each nonzero block,
multiply its signed count by the sum of the rendered paragraph sizes.
Cache those sizes by paragraph position for this batch. Both encodings
render exactly 14 paragraphs. This works because each paragraph has
its own tags, newline and escaping. The size of a concatenation is the
sum of those independent sizes.

For B block references, Q requests and P distinct positions visited
in nonzero blocks of length at most six, this needs expected O(B + Q)
dictionary and arithmetic work plus rendering those P paragraphs.
The cache costs O(P) entries plus a frequency table for the current
request. Counting blocks can cost more than a
single join when most blocks are unique and short. A practical hybrid
could collect signed endpoint multiplicities when a small layout has
many repeated pairs, then send the weighted spans to the existing
shared prefix. Keep endpoint cancellation for long overlapping ranges
so that unchanged interiors stay unmeasured.

## Additional checks

Run `python3 -B audit.py` with the reviewed original and improved
Python files as the two arguments in that order. The independent
reference expands the signal formula by sample, renders quoted ASCII
paragraphs, and visits every itinerary point in travel order. The
audit checks exact integer tuples, request order and previously
returned replies after subsequent calls. Both implementations agreed
with the reference on all 14,967 answers across 20 batches.

The small grids cover all valid starts, widths and strides from zero
through five on a fixed five-sample signal with up to four taps in
−1, 0, 1. They include every pair of layouts of up to two ranges on
two paragraphs and every pair of paths of up to two directed stretches
on three points. Other cases exercise empty inputs, simultaneous
endpoints, adjacent connectors, repeated loops, local size boundaries
and seven orderings of deferred spans in two separated groups of tiles.

A separate signal places a sample of magnitude 2 to the power 4096
at the first of 512 positions. Only the first requested window includes
it, yet the dense prefix has 512 noninitial values of at least 8193
bits each. This illustrates the cost of unbounded arithmetic outside
the unit-cost model. The checks are finite and cannot certify every
possible layout or filter.
