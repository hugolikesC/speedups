# When the best decision is to run the loop

Imagine sending eight ticket prices to a single function that can also handle a billion tickets. The function takes less than a microsecond to add the eight prices. A tool that reads the function, recognises the arithmetic and decides the loop is too small to change can spend hundreds of times that long reaching the right conclusion. Can we reach it earlier?

Version 0.40 changes the choice made by `Accelerator().run_loop`. The function and the arguments arrive together, so the engine can look at both before opening a file. The reusable decorator has a different job. It sees the function before anyone supplies the arguments and can reuse its work across many calls. This change leaves the decorator alone.

The key question is how far a counter could travel. A supported range gets its endpoints from integer arguments or constants. Put them on a number line with zero, including any defaults that might supply missing arguments. A step of one can cover at most the distance between the extremes. A larger step can only shorten the trip. Counting down makes no difference to the bound.

Two small ranges can still make a substantial grid. Nineteen rows of nineteen places give 361 visits, below the existing cutoff of 384. Twenty rows of twenty places give 400. When it matters, the engine checks whether the function could contain two loops. A second range may be hidden inside a generator. Some versions of Python can put a small number in an instruction without listing it in the constants. The check allows for both possibilities. An unknown instruction layout sends the job to the full reader.

A successful early test has exactly one consequence. Python runs the original function. The engine cannot use that test to replace a calculation, skip an error or assume that an unfamiliar function does little work. A large price alongside a small count may still force a source read. Accepting that cost keeps the test simple.

We tried seven collections with 24 jobs apiece. In an existing interpreter we made a new engine for each job and charged for everything from construction through the returned answer. At size eight the new test let 93 to 97 jobs skip the reader. Another 27 already took an early exit. No arithmetic shortcut was appropriate. Across the full 168, the old engine averaged 198 to 220 microseconds per job. The new one took 71 to 79. The improvement ranged from 2.77 to 2.93 times across two passes on two versions of Python.

The biggest gain applied to one group. On just the calls that avoided reading the source thanks to this change, the previous engine took 60 to 70 times as long. Even here the new engine lost every comparison with calling the small function directly. Across all 168 tiny jobs plain Python averaged less than one microsecond per call. If you know the size, you can often make a better choice than the engine.

At size 100,000 both versions chose the same 133 shortcuts. Plain Python took 4.64 to 5.37 times as long as the new engine overall. That advantage was already available. One set of route questions had a substantial slowdown on the second pass of Python 3.15. The full tables retain it. Across all seven collections neither version had a consistent large advantage over the other at this size.

Starting a fresh interpreter costs much more than reading one small function. Neither of the two collections measured from launch to exit met our threshold for an improvement. Direct calls remained the better choice on these small examples with both empty and prepared bytecode directories.

Across Python 3.10 through 3.15, all 4,258 compatibility cases kept their decisions, including 855 that raised exceptions. Another 178 examples came with known answers for ranges too large to visit in full. Both versions recognised 156 and declined 22. Those misses point to a different question. Can an exact formula still work when the first position is far from zero? See the [results](RESULTS.md).
