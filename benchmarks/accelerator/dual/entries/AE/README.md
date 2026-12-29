# Choosing where to reuse a two-stage calculation

Suppose a rack has twelve numbered bins per shelf. The first stage maps bin numbers 1, 12 and 13 to shelves 1, 1 and 2. The second prints a sign for each bin. A table keyed by bin number would have three misses. A table keyed by shelf number can reuse the first sign for bin 12. When a bin itself repeats, its sign can instead be reused before either calculation.

## Decisions during the first call

Jobs shorter than 32 items use direct evaluation. For longer jobs the first 16 positions of each block, or the whole block if shorter, are evaluated in order using two dictionaries. Every answer goes straight into the output. An input hit saves both stages. Otherwise preparation runs and a hit on the prepared value saves the second stage.

If either dictionary sees at least two hits, the rest of that block uses just the dictionary with more hits. Ties favor the input because it skips both calculations. The next block then covers up to 256 items. With few hits, the rest runs directly and the block size doubles from an initial 64 up to 1,024. Dictionaries retain sampled keys across blocks. This allows a cycle longer than the sample to show up later, even after a stretch of distinct values.

## Boundaries and costs

The first input and first newly prepared value in a sample select the key types for the two dictionaries. Each admits one exact type from int, str and bytes. An ineligible choice disables that table. A change of selected type clears the table. Other types at that stage pass through directly, so even text and bytes with matching hashes are never compared.

Membership tests distinguish missing keys from results such as False and None. Dictionary equality resolves integer hash collisions. Each finish is resolved before the next prepare. Callback errors propagate, with StopIteration reported as RuntimeError.

Each stage reserves room for a whole block by clearing its dictionary if necessary, keeping at most 4,096 entries. Storage also includes the output and temporary block slices. All tables are local to one call.

Short samples can miss a cycle or favor a strategy that stops helping midway through a block. Mixed types can limit reuse, and clearing can discard useful entries. Type checks, table maintenance and slicing can outweigh the savings when callbacks are cheap or nearly all values differ.
