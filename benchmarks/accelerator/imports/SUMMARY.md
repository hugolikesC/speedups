# The cost of asking for statistics

A batch of three numbers is a poor place to look for savings in arithmetic. It is a good way to expose startup costs. A program that started Python, imported the accelerator and mapped the absolute value function over three integers brought in a surprising amount of code before any useful work. Much of that code supported a feature the caller might never request. Removing it from the initial import made the first ordinary answer available several milliseconds sooner.

## Where the delay came from

The accelerator keeps track of how many items it examined, how many scores it computed and which strategy it used. These counters are helpful when deciding whether reuse pays. The public record is a named tuple. Defining the type brought in Python's typing machinery as soon as the module loaded. Merely importing the accelerator paid for constructing a diagnostic record even when the caller only wanted a tuple of values.

The change keeps the same fields and public names. A successful call can hold its counts in a small ordinary tuple. The first read of the statistics constructs the named record and publishes the class for later use. Asking for the class explicitly also loads it. The [compatibility tests](../../../tests/test_lazy_stats.py) cover access through the module, identity of the type and serialization. Keeping one published class matters when several threads ask for the first record around the same time.

## What a new interpreter saw

The [experiment](README.md) ran each side of each comparison in a new process. The clock began immediately before importing the accelerator inside that process. Starting the interpreter itself fell outside the timer. With precompiled package bytecode the import alone fell from 5.70 to 1.15 ms on CPython 3.13.18 and from 6.89 to 1.23 ms on 3.15.3. The new import loaded six modules on each build. The earlier version loaded 20 and 27.

Including creation of the default engine, binding the function and returning the three answers changed the figures very little. On the first interpreter the median fell from 5.71 to 1.17 ms. On the second it fell from 6.86 to 1.24 ms. The new version won all eight paired trials on each interpreter. Those ratios of 4.86× and 5.55× apply to that interval and that tiny calculation. They compare two revisions of the library. Calling the built-in function directly requires none of this package setup.

An installed package often has bytecode available. A source checkout can make Python parse and compile its modules on demand. We also measured that condition. The map took 8.88 ms before and 5.31 ms after the change on 3.13. The pair on 3.15 was 10.65 and 5.81 ms. A first integer job needs additional code, so even with bytecode its ratios were lower at 1.82× and 2.03×. The [complete table](RESULTS.md) separates each of these cases.

## What happens when a caller needs the counters?

Reading statistics immediately used nearly all the saved time. With bytecode the full interval on 3.13 moved from 5.65 to 5.60 ms and the interval on 3.15 from 6.95 to 6.94 ms. In source runs both medians rose slightly. The caller who needs the named record immediately still pays to load the type. In a continuous service that cost may happen only once over a long lifetime. A short script that consumes the result and exits can avoid paying it entirely.

Both sets of timings came from one shared arm64 Mac. Each fresh process could benefit from operating system caches. The [probe](probe.py) keeps the module lists, raw pairs, build details and file fingerprints alongside the timings so a reader can verify which work moved and which work stayed. When applying the idea elsewhere, first measure what an actual caller needs to consume. Include logging, statistics and serialization if those operations must finish before the caller can proceed. Measure the same operation in a process where typing is already loaded as well. Another package may have paid that cost first.
