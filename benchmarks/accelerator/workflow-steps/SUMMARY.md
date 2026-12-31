# Follow a route once and answer many walks

A [scrolling news display](applications/AS/README.md) fits whole words on each line. Given the first word, the layout determines the next line’s first word and the adjustment needed to fit the spaces. A preview might start at a bookmark, skip thousands of lines and ask for the next word and the accumulated adjustment. Replaying the entire bulletin for every bookmark can mean measuring the same line many times.

That example has two features that matter. Each state has one successor and leaving that state adds a fixed amount to a running total. The amount can be negative. A state reached twice must start the same sequence both times. The difference between the totals at those visits is exactly the cost of one trip around a cycle. Multiplication accounts for any number of complete trips. Only the remainder needs individual attention.

For example, let state zero lead to one, one to two and two back to one. The three departure costs are seven, minus two and five. After seven steps from zero, the result is state one and a total of sixteen. The initial seven is paid once. Three full circuits contribute exactly three each, for another nine.

## Sharing the route

Working out one cycle per question already avoids a long replay. But the same cycle can occur in answers for many starts. Sometimes the routes even join well before reaching a cycle. The [selected method](python/BY/README.md) records paths inside a single call. It keeps a running sum for each position. Once a new path meets an old one, an adjustment aligns their totals. A question ending in an older branch can skip several junctions at once. A question reaching the cycle can use division to find its final position.

For one question the solver avoids an index. It checks for a return to an anchor in windows of increasing length. On very short walks it just takes the requested steps. No path remains available to a future call. A new set of departure costs always gets a new calculation.

## Evidence from five sizes

The [development screen](CHOICES.md) compared 24 methods in 6,912 calls on familiar applications. We published the two finalists before opening 24 more applications. For each new one the large test used 4,096 states and 128 requests of 8,192 to 16,384 steps each. In the first pass the direct loops took 1,102.89 milliseconds in total across the 24 job medians. The selected method used 6.38 milliseconds. The corresponding figures on the second pass were 914.19 and 6.46 milliseconds. The ratios were **172.83× and 141.52×**. All 24 jobs improved on both passes.

For a stronger comparison, finding each orbit separately took 5.40× and 4.92× as long as sharing paths on those large jobs. Both methods skip cycles. That difference gives a better sense of the value of reuse within a batch. For 1,024 requests per job and horizons up to 10¹⁵, doubling transitions across every state took 19.00× and 20.51× as long as the selected method. No direct loop ran to that horizon.

## Where the shortcut loses

All 24 short jobs favored direct loops. Those jobs used three requests of at most six steps each. Another method, [BO](python/BO/README.md), won every medium job on both passes by organizing branch lookups differently. It was slightly faster in total on the large group too. The choice made during development stayed fixed for both passes. A ranking on familiar programs can mislead even when all the answers are right.

All [11,760 confirmation calls](RESULTS.md) produced the expected state and exact signed sum for every question in order. The comparison used CPython 3.13 and 3.15 on one Apple Silicon Mac, with five interleaved calls per method and job. The second pass reversed both orders. Timings start after import with validated tuples already in memory. They include building the local index. A caller reading a large graph to ask a single short question may spend much more time loading and checking the graph than answering the question.
