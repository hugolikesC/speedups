# How much does a C loop save when Python has repeated work?

A program that generates page links might get thousands of records but only a few dozen different titles. If the link depends entirely on the title, the program can build it once per distinct title. The harder question is whether moving the loop and the dictionary lookups into C still helps once Python already skips that work.

On an arm64 Mac running CPython 3.15.3, a batch of 4,096 titles drawn from 64 values took 6.29 milliseconds with a list comprehension. A fresh Python functools.cache brought that down to 315 microseconds. The optional extension finished in 242 microseconds. Both caches ran the function exactly 64 times. The native improvement over the strongest Python method was 1.30×. Most of the original saving came from reusing answers, something ordinary Python already does well.

There is a large up-front cost. Compiling and loading the extension took 909 milliseconds on that run. At the measured warm saving per title batch, a process would need about 12,473 such batches to cover setup. That estimate assumes similar conditions over time. Compiling for a one-off job was a poor trade. Setup varied from 223 to 1,359 milliseconds across the four interpreter builds tested.

## Where the extra work pays

With 32,768 integers drawn from 64 keys, the function only adds 19. The best Python control was the comprehension at 805 microseconds. Native reuse took 545 microseconds, a 1.48× advantage. The same loop lost sharply when every integer was new. The comprehension then took 813 microseconds, the direct C loop took 993 and the C dictionary took 1,850. Having one repeated position in four was still insufficient. The dictionary needs enough hits to cover hashing, storage and lookups.

For repeated byte strings the gain over the best Python method was 1.46×. For records with an explicit title projection it was 1.20×. That projection runs once per input, including on hits. Across CPython 3.10.22, 3.13.18, 3.14.8 and 3.15.3 the repeated cases favored native reuse. The tiny case was sensitive to timer overhead. The synthetic workload tells us little about an unseen stream's likely repetition rate.

## What the extension promises

The direct loop calls a Python operation on every row. The reuse loop calls it on the first row for each key and returns the same answer object on later matches. Each invocation has a fresh dictionary. Inputs must be exact lists. Reuse keys must all have one exact type chosen from integer, string and bytes. A key function can extract a stable value from an unhashable record. Callers must ensure equal keys imply interchangeable results. Immutable answers and pure operations fit that requirement.

The C routine holds an owned reference to each input before callbacks start. It replaces those references with answers in a private array. A returned list is constructed only after every call succeeds. A failure releases the partial work and propagates the exception. Tests cover collisions, reference counts, aliases, exceptions, re-entry during cleanup and callbacks that resize the original list. Each interpreter also passed 216 differential batches covering 73,011 positions.

## Reproducing the comparison

The benchmark includes map, a comprehension, two one-pass memos, grouping and functools.cache where applicable. It checks every result. Fresh inputs are generated outside the timers. Two balanced rotations give 16 trials per method, or 14 for unhashable records. The first sweep and build costs are recorded separately. Each comparison uses the fastest Python median for that batch.

From this folder, run `python3 -B compare.py py315.json` to verify the saved data without compiling. To run the checks, use `python3 -B check.py --build`. To time a fresh build, use `PYTHONHASHSEED=186917 python3 -B bench.py --build`. Building requires a POSIX GIL build of CPython, matching headers and a local C11 compiler. All compiled files stay in a temporary directory.