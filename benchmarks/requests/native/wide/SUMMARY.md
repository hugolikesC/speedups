# A smaller cache and a faster cache won different tests

Imagine a delivery desk where a quote can depend on several smaller questions. An edit changes one rate. Should the desk discard every old quote, check some inputs or follow a list of readers? And if the catalog allows a million questions, how much space should it set aside before the first request arrives?

[This study](README.md) separated those decisions. NativeDirect throws away saved answers when any input really changes. The released Masked engine remembers which inputs an answer read, including reads made by its children. Different inputs can share a bit. A collision costs extra calculation while preserving correctness. D uses the same test but creates entries as questions arrive. B records short lists of reads and packs longer ones into blocks. E keeps links back to readers and follows them when a value changes.

## What transferred

The [three designs](sealed/README.md) came from one contributor. Paired seeds give a second example of each workload but do not add independent applications.

D won the [development comparison](CHOICE.md) on CPython 3.13. Its 50 stream medians added to 233.117 ms against 238.144 for Masked. We fixed the choice before opening three new applications, each with two seeds. The 22 older wide streams and a review pane had already been published. Their measurements count as known examples.

Across the six new streams D took 35.121 ms on 3.13 against 35.002 for Masked. On 3.15 the totals were 33.820 and 33.428 ms. D won only two pairs on the first version and one on the second. The development lead did not carry over.

The [complete tables](RESULTS.md) show a more promising alternative. B took 30.351 and 29.092 ms. It finished ahead of Masked in all six comparisons on both versions. That makes B worth another test. It was one of several alternatives examined after selection, so these results cannot serve as a fresh test of a decision to ship B.

The six streams contained 52,348 requests in 672 batches for guide localization, delivery quotes and meter reconciliation. NativeDirect invoked application code 198,505 times. Masked and D each made 115,067 calls. B and E each made 94,377. The last two reached the same count by different routes. Their elapsed times differed. On 3.13 the handwritten specialists finished in 16.835 ms combined. Even B lost to them on four streams.

## What changed in memory

With 65,536 possible questions and just 128 reached, [allocation tracing](memory/RESULTS.md) on 3.13 showed 10,625,432 bytes for Masked and 164,760 for D. That is a 98.45% reduction in this allocation measure. A dense table can reserve many pages the process never touches.

The [separate process study](resident/RESULTS.md) ran 120 fresh workers on a single Mac. On the sparse example, the median increase in resident memory from a prepared worker through its first batch was 2,064 KiB for Masked and zero for D on 3.13. Zero can mean reuse of pages the worker already held. One page here is 16 KiB. With 8,192 questions reached, the changes were 10,256 and 560 KiB. Reaching all 65,536 reversed the ranking on 3.13. Masked added 10,384 KiB and D added 11,032. With 3.15 the dense example favored D.

## What to measure in an application

Count distinct questions touched over the cache lifetime, then check how many answers are invalidated per edit. A small working set can justify sparse storage if request time stays similar. For busy programs with overlapping dependencies, compare the cost of tracking reads with the cost of repeating the calculation.

All measurements came from one arm64 Mac. The clocks include construction, valid edits, complete replies and release with extensions already loaded. Replies were retained and checked separately. The [driver](confirm.py) and raw records support replay. A second Python version on the same machine is useful evidence about sensitivity to implementation details. Hardware and production traffic remain open questions.
