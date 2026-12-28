# Sharing postprocessing for new inputs

Different items can produce the same raw score. Even when every input is new, a pure second stage needs only one evaluation per distinct score to obtain all its results. The trade-off is the work of finding and storing those scores.

The loop computes the current score vector first. An unchanged request with no field edits can reuse the previous reply directly. Any supplied replacements take effect before scoring. This covers conditional reads without building a field index. Equal score vectors also permit replay after edits or a change of items. If every raw score is equal, a full reply needs one post value and a ranking needs none.

## When the loop builds a table

For a nonconstant vector of at least 32 positions the loop samples at most 48 scores. The two halves use consecutive strides to reduce alignment with periodic data. Three repeated sample positions or three distinct scores shared with the previous sample enable a lookup table. Hits at both endpoints in an existing table also enable it. Otherwise the loop maps the post function directly.

The first direct evaluation can therefore avoid building an index. If a later sample shows overlap, the loop can populate the table from the preceding raw scores and their already computed values. It retains such a pair of vectors for indexing only up to 4,096 positions. The table holds at most 4,096 entries, clearing on overflow. Every hit uses exact integer equality. A miss computes the post function on the actual score, so a bad sampling decision affects work only.

For example, with inputs 0 through 95, a score equal to the remainder modulo four and a post result equal to the remainder modulo two, the sample enables sharing. Four post calls suffice. The top four positions are 1, 3, 5 and 7. They come from two different raw scores. The loop takes ties in position order, either by finding successive occurrences of the maximum or by a stable descending sort.

## Limits

For n positions, materializing and comparing vectors takes linear space and work apart from callback and integer costs. Dictionary operations have expected constant cost per entry. A ranking can take O(n log n) work. A direct map can cost less for unique scores, very cheap callbacks or a sample that overstates reuse. Regular spacing can hide repetition, and shared endpoints can conceal an otherwise new batch. Repeated input keys within a mixed batch still incur separate score calls. A field change can trigger fresh scores even when the changed field was never read.
