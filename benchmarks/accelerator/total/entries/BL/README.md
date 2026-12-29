# Format one verified cycle and replay it

In a periodic input spanning at least two cycles, the midpoint key
appeared earlier. After preparation, the last key can reveal even a
partial second cycle. A gap between occurrences suggests a period.
Comparing the whole sequence or its overlapping slices proves it.

Each stage can process one period and repeat its answers, including any
partial tail. Irregular repeats, even inside a period, can share a
dictionary. If grouping removes at least one eighth of the calls, the
mapper fills the dictionary in insertion order and gathers every position
with `itemgetter`. It restores the two stages in reverse order.

Costly formatting can justify the extra scans and linear storage. The
selected keys can miss repetition elsewhere. Conversely, take 64 distinct
numbers and replace positions 32 and 63 with the first, counting from zero.
With identity preparation both stages build and discard a dictionary
without saving any calls.
