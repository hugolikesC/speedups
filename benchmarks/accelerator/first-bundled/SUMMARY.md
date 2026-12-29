# When the repeats arrive late

A batch can start with a thousand different values and end with the same few labels repeated over and over. A choice made from the beginning alone can miss the most valuable part. We tested a different rule in the native map. It can reconsider whether reuse is worthwhile when it reaches another block. On this particular ordering of the data it finished **1.83× and 1.81× faster** in aggregate than direct Python. The caller had just one batch and no training examples.

The [experiment](PLAN.md) uses 99 existing applications on a single arm64 Mac. Each supplies a pure calculation on integers, text or bytes, a generator of valid inputs and a specialized alternative for the whole batch. We used five new seeds, three sizes and four patterns of repetition. Every method returned all positions of the answer on both CPython 3.13.18 and 3.15.3. The results below follow that order. These are new inputs for familiar code. They offer no estimate of how often an arbitrary program in the world will benefit.

## A small table with a second chance

The native method checks that items have the same exact eligible type. It examines a block of at most 1,024 positions for evidence of repeats. A block can also inherit a decision to reuse when at least a quarter of positions in the previous one were hits. Each table lasts for a single call. It can hold up to 4,096 entries, and a lookup inspects at most eight slots. Equality is checked before sharing an answer. A missed opportunity can cause an extra evaluation. Giving another value the wrong answer would be a correctness failure.

A direct map is hard to beat if most of the work consists of calling an inexpensive function once on each new value. Across the all-unique batches the ratios were just 1.006 and 1.007. With repetition throughout the batch they reached 9.63 and 9.19. With repetition in only the first half they were 1.80 and 1.79. Reversing those halves produced the lead result above. For the larger repeated batches we used sixteen copies of each distinct key. The method still has to deliver every result in order.

## The comparison that matters

Across all 5,940 jobs on each interpreter, summed elapsed time fell from 7.64 seconds to 4.20 and from 7.09 to 3.92. Those ratios are 1.82× and 1.81×. The bundled method won 3,649 and 3,781 individual calls and lost 2,276 and 2,147. The remainder tied. Taking the median time across five different seeds within each application, size and pattern before summing gave ratios close to 1.81 on both builds.

The direct loop is only one alternative. A few lines of Python can build a dictionary of distinct keys, compute each answer once and look up the results in order. Against that method, the native advantage narrowed to 1.159× and 1.176×. Against the application authors' own implementations it disappeared. Those took 2.05 and 2.10 seconds in total. For example, recognizing that only a few bits of a number affect the output can make an entire conversion unnecessary. Even perfect duplicate detection cannot see that two different values encode the same information. A programmer who knows the meaning of the data may have a better way to do the job than any general map.

## Choosing a boundary

The clock covers a whole first call after importing the package and loading the extension. It includes deciding what to reuse. It excludes installation, process launch and loading code. In the eight-item jobs, the native method lost 1,752 and 1,822 of the 1,980 comparisons with direct Python. The time saved by avoiding a few calls can easily be smaller than the setup cost.

Use [the detailed tables](RESULTS.md) to compare a relevant size, distribution and baseline. For a program that runs once and exits, start instead with [the fresh-process study](../installed/RESULTS.md). In either case keep a direct implementation for testing. A callback with side effects, mutable results or dependence on object identity cannot safely use this shortcut.
