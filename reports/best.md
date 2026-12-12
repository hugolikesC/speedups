# Which speedups would we use again?

Our strongest practical gains came from reusing earlier work. How much that saves depends on what the program already remembers. These local comparisons hold the answers fixed.

## Start with a complete workflow

A [Git history scan](../labs/history/SUMMARY.md) produced Python outlines for 6,454 paths across 16 consecutive revisions. Only 423 different file contents occurred. Parsing each occurrence took 7.604 seconds. Checking each Git blob once cut that to 0.759 seconds. Asking Git for all the changes together and updating the previous result map took 0.548 seconds. Every path and revision matched the fresh scan.

That is 13.88× over the rebuild and 1.39× over ordinary reuse. How much came from processing fewer paths? In a [second comparison](../labs/history/strong/README.md) both plans reused answers and launched the same three Git processes. Reading changes won by 1.095× on this history and 1.022× on an earlier one. A result that depends on imports, neighboring files or a path needs a more complete key.

On [16 newer revisions](restarts.md), reuse across independent Python processes gave 5.06× for Python outlines.

## Make an exact calculation cheaper

The [search planner](planning.md) considers eight ways to order 338 files. It returns both a fixed order and a distribution over orders. Integer comparisons preserve the ordering of rational events without repeatedly reducing fractions. On Python 3.15, preparing both outputs fell from 12.42 ms to 1.62 ms. That 7.67× gain covers planning. File reads cost extra. All six test inputs improved across three Python versions, with ratios from 4.31× to 9.23×.

A [low-bit test](../labs/arithmetic/TRANSFER_SUMMARY.md) answers a yes-or-no question about a product. With a tiny threshold of 2^47 + 39 and batches of eight varying 4,096-bit pairs, the CPU gain was 57.3× over direct arithmetic and 9.30× including input generation. A middle threshold gave about 2× for prepared pairs. Direct arithmetic won at 64 bits.

## Keep just enough state

The [editor example](../benchmarks/changes/validated/SUMMARY.md) needed 45 fresh computations for 388 outline requests. The program recorded each field it had read, including absent fields. If those observations held after an edit, the result could be reused. Across two editor tasks and two seeds, [map_edits](../docs/validated.md) took 6.60 ms against 24.63 ms for rebuilding and 6.71 ms for a simple validation loop. On a mixed retest the package beat rebuilding in only 12 of 24 observations.

A [cycle of 17 IDs](../benchmarks/batched-cache/cycle/SUMMARY.md) showed how much a single cache entry can matter. At 16 entries, least recently used eviction missed on every one of 4,112 JSON requests. Grouping requests with [map_batches](../docs/batched.md) cut 16.42 ms to 0.76 ms using temporary storage. Giving the ordinary cache one more permanent slot cut it to 0.20 ms. If each answer must arrive before the next request, grouping is unavailable.

On [24 new synthetic tasks](../benchmarks/batched-cache/native/confirmation/SUMMARY.md), the compiled cache beat 16-slot LRU in 143 of 144 median comparisons over two seeds and three Python versions. Summed medians on Python 3.15 fell from 34.58 to 27.35 ms. LRU with the batch cache’s peak slot count took only 25.36 ms.

## Can software pick the shortcut?

We chose [one experimental policy](../benchmarks/confirmation/SUMMARY.md) before seeing sixteen new batches. With two seeds on Python 3.15 the total fell from 30.01 ms directly to 18.30 ms. The best single fixed loop took 27.49 ms. Picking the best loop independently for every observation took 17.43 ms, with the benefit of hindsight. The selector beat direct execution on half the batches per seed. It lost every comparison against that last standard.

[No strict speedup covers every program and input](universal.md). Test the cheapest alternative that already reuses work. Include setup, check the full output and keep the losses.
