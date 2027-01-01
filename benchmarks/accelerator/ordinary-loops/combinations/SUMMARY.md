# Eight new programs took a shortcut

A printer charges a different amount for each digit. How much ink will a long run of page numbers use? One [program](fresh/CO/workload.py) converts each page number to text, turns each character back into a digit and looks up its price. With ten prices and consecutive numbers, a shortcut can count how often each digit appears in each position. Subtract the counts below the first page from the counts below the stopping point. If the run starts at zero, include the single zero printed on that page.

Another [printer](fresh/BH/workload.py) builds a dictionary from characters to prices. Its mathematical problem is almost identical. The automatic reader recognises the first program and leaves the second alone. A reliable shortcut has to account for how the actual function computes the answer, including any work it does before the loop.

## Starting with the misses

An [earlier comparison](../field/RESULTS.md) gave a stark result. On 24 varied programs the wrapper failed to find a single shortcut. Six of those programs suggested combinations of operations that could work together. Several dimensions change while a bin grows. A storage bill rounds each month’s requirement and applies a final price. Two clocks repeatedly wrap back to zero. A rail journey costs more when a movement changes lines. A stamp machine charges by the printed digit. Ticket sales face a new limit halfway through a run.

Version 0.39 recognises all six examples. The remaining 18 still use ordinary Python. Since inspecting these programs informed the design, a separate collection matters more for judging how far the change travels.

## Twenty-four more questions

The [new set](QUESTIONS.md) includes several questions deliberately related to these calculations. The writers chose their own implementations. Eight used a shortcut at the larger setting of 100,000. All eight won their individual timings in both passes on both interpreters. Across those eight, plain Python took 24 to 43 times as long. Across all 24 it took 1.49 to 1.52 times as long. The other 16 still had to finish.

Each attempt paid for a fresh wrapper and one call in a running interpreter. At the smaller setting of 64 the plain functions averaged around six microseconds. The wrapper added another 105 to 132 microseconds per job on average. Every attempt at that size used the original calculation. For a single small job the practical advice is to call the ordinary function directly.

The [targeted comparison](TABLES.md) uses another 24 functions written for the six forms. At 200,000 positions all qualified. The plain functions took 44 to 70 times as long after imports. With an interpreter launch and prepared bytecode, that fell to 1.35 to 1.38 times. With empty bytecode directories one Python version missed the required 1.10 ratio. Only the targeted programs were measured from launch.

## A faster way to compare schedules

For every interval in which one clock holds its reading, count how long the other displays that same label. From one interval to the next, their relative timing changes by a fixed amount. A [short derivation](schedules/DERIVATION.md) turns the repeated comparison into four sums that the existing integer arithmetic can handle. Even the common cycle can be skipped.

Near the previous prototype’s cycle limit that prototype took 2,214 to 2,898 times as long as the new arithmetic. It won on short cycles. These [timings](schedules/TABLES.md) isolate the calculation. For a separate group of examples over 100 billion positions the median time to build a wrapper and call it once was about a third of a millisecond, with imports ready. No giant ordinary loop was timed. The 370 worked examples include negative starting times and differing tick lengths.

All measurements were made on one Apple Silicon Mac with CPython 3.13 and 3.15. The [full report](RESULTS.md) includes the rejected calls, raw samples, independent checks and the limits of each comparison.
