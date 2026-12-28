# When to build a byte frequency table

A text inspector asks how many commas, line feeds and tabs appear in a buffer. It repeats that request whenever a view refreshes. The first refresh gives little reason to count all 256 byte values. A palette editor requesting a histogram of all color indices in an image gives a stronger reason. Both programs can use the same rule to decide how much to index as requests arrive.

The input is an immutable byte string. Each batch lists the byte values to count. The caller receives one exact count per entry, in order, including duplicates and zeros for absent values. A batch may be empty. The algorithm sees the entire current batch and no future requests. Changing the source requires a fresh index. This contract covers raw separators, palette indices and one-byte station identifiers. Counting commas inside quoted fields separately would require a parser.

## Choosing what to count

A built-in count scans the buffer for one value. A histogram makes one pass and updates a counter for every byte. Those operations have different costs. Let B be the cost of building the full table and G the cost of one scan minus the cost of one lookup. If G is zero or negative, keep scanning. Otherwise divide B by G and round down to get a budget K. In this model, more than K queries justify building the table up front.

A cache miss costs an extra R over a lookup, including the scan, Python callback and insertion. When R exceeds twice G, the algorithm counts requests by batch. It serves whole batches with the built-in count until the next batch would exceed the remaining budget. It builds the table before answering that batch. Only one budget check is needed per batch.

When R is at most twice G, count distinct values. The first request for a value scans the source and saves the answer, even if zero. Repeats use the saved count. On the next distinct request after K misses, fill the dictionary with all 256 answers. When K is below 256 and the first nonempty batch is longer than K, inspect up to twice K plus two entries. Finding more than K distinct values there permits an immediate build.

## What the budget covers

For the batch rule, subtract the common lookup cost from every strategy. Until the budget runs out, direct scanning costs at most B. Once demand justifies the build, the algorithm has spent at most B on scans and B on construction. That bounds its excess cost at twice the cheaper option. This guarantee depends on the cost model. Setup arithmetic, batch checks, the optional prefix copy and set construction, and output allocation still cost work. The full build initializes 256 entries, copies counts from a temporary histogram and releases it.

## Observed work and limits

The checked examples in `experiment.py` use the cost of scanning one byte as a unit. For n input bytes, the illustrative prices are B = 2,048 + 32n, G = n − 32 and R = n + 256. On a 16,384-byte buffer, 64 refreshes requested 192 counts. Direct counting supplied 3,145,728 bytes to the count operation. The online rule scanned three times, supplying 49,152 bytes, matching simple memoization. On a 4,096-byte image with K = 32, the first 66 requests established enough distinct values to build immediately. That meant 4,096 histogram updates in place of 256 direct scans.

The batch rule can miss concentrated demand. On a 128-byte source, 65 separate requests for the same value led to 64 scans and a build. Memoization needed one scan. A single query can also pay for a cache entry that nobody reuses.

The new programs in `trial.py` apply the same budgeting idea to edits in an ordered sequence of byte transformations. They render a sprite after palette changes, count the origins feeding a terminal after depot transfers and predict battery charge after schedule changes. They keep prefix and suffix tables near the edit and switch to a balanced tree when movement consumes the budget. Scattered palette edits test the cost of building both indexes.
