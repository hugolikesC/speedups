# Which speedups would we use again?

The strongest practical result came from keeping the answer to a question that a program was about to ask again. How much that helps depends on what the program already remembers. All times below come from local measurements. Each comparison holds the requested answers fixed.

## Start with a complete workflow

A [Git history scan](../labs/history/SUMMARY.md) produced Python outlines for 6,454 paths across 16 consecutive revisions. Only 423 different file contents occurred. Parsing each occurrence took 7.604 seconds. Checking each Git blob once cut that to 0.759 seconds. Asking Git for all the changes together and updating the previous result map took 0.548 seconds. Every path and revision matched the fresh scan.

That is 13.88× over the rebuild and 1.39× over ordinary reuse. How much came from processing fewer paths? In a [second comparison](../labs/history/strong/README.md) both plans reused answers and launched the same three Git processes. Reading changes won by 1.095× on this history and 1.022× on an earlier one. A result that depends on imports, neighboring files or a path needs a more complete key.

## Make an exact calculation cheaper

The [search planner](planning.md) considers eight ways to order 338 files. It returns both a fixed order and a distribution over orders. Integer comparisons preserve the ordering of rational events without repeatedly reducing fractions. On Python 3.15, preparing both outputs fell from 12.42 ms to 1.62 ms. That 7.67× gain covers planning. File reads cost extra. All six test inputs improved across three Python versions, with ratios from 4.31× to 9.23×.

A more specialized [arithmetic test](../labs/arithmetic/TRANSFER_SUMMARY.md) often settles a rounding decision by examining just the low bits. With varying 4,096-bit operands, the gain over direct arithmetic was 57.3× for prepared pairs and 9.30× when generating fresh inputs. Direct arithmetic won at 64 bits. The rule answers one yes-or-no question about a product.

## Keep just enough state

The [editor example](../benchmarks/changes/validated/SUMMARY.md) needed 45 fresh computations for 388 outline requests. The program recorded each field it had read, including absent fields. If those observations held after an edit, the result could be reused. Across two editor tasks and two seeds, [map_edits](../docs/validated.md) took 6.60 ms against 24.63 ms for rebuilding and 6.71 ms for a simple validation loop. On a mixed retest the package beat rebuilding in only 12 of 24 observations.

A [cycle of 17 IDs](../benchmarks/batched-cache/cycle/SUMMARY.md) showed how much a single cache entry can matter. At 16 entries, least recently used eviction missed on every one of 4,112 JSON requests. Grouping requests with [map_batches](../docs/batched.md) cut 16.42 ms to 0.76 ms using temporary storage. Giving the ordinary cache one more permanent slot cut it to 0.20 ms. If each answer must arrive before the next request, grouping is unavailable.

The [compiled loop](../benchmarks/batched-cache/native/SUMMARY.md) won all 72 comparisons with the built-in cache at 16 slots in 12 workloads. On Python 3.15, time fell from 19.74 ms to 17.14 ms. Plain computation still won eight of 24 comparisons. Compiling the helper took 140 ms and it needs extra space inside a list.

## Can software pick the shortcut?

We chose [one experimental policy](../benchmarks/confirmation/SUMMARY.md) before seeing sixteen new batches. With two seeds on Python 3.15 the total fell from 30.01 ms directly to 18.30 ms. The best single fixed loop took 27.49 ms. Picking the best loop independently for every observation took 17.43 ms, with the benefit of hindsight. The selector beat direct execution on half the batches per seed. It lost every comparison against that last standard.

[No strict speedup covers every program and input](universal.md). Test the cheapest alternative that already reuses work. Include setup, check the full output and keep the losses.
