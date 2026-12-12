# A faster program before the first call

Consider a command that reads one job, returns one result and exits. A faster inner loop saves very little if most of the time goes into starting Python and loading libraries. In our dashboard example a single export consists of 64 complete JSON documents. The output is 233,585 bytes. We could halve the time in the checked Python version without changing a single instruction in the writer.

The package exposed dozens of names from one place. Importing the writer also loaded tools for asynchronous requests, thread pools, planning, search and statistics. A short exporter paid for all of them. The [current initializer](../../speedups/__init__.py) keeps the public names and a map to their defining modules. When the caller first asks for a name, Python imports the relevant module and stores its exports. Later calls use the cached bindings. The [guide](../../docs/imports.md) explains submodules and public names that coincide.

## Measure an actual launch

A [paired trial](RESULTS.md) compared this design with the [old initializer](eager.py) in otherwise identical copies of the package. Every measurement begins before starting the interpreter and ends after it exits. It includes imports, the short calculation, producing the complete answer and shutdown. The parent checks every reply. A control prints the same short string as the import case without using the package at all. The complete startup study used 832 processes across the two runtimes. We discarded only the declared warmups. Each measured block alternated the order of the two initializers and compared the mean of two launches per method. This helped identify changes in system load.

On CPython 3.13 a small order calculation with Graph fell from **95.913 to 44.002 ms**. On 3.15 it fell from **93.337 to 45.571 ms**. A fixed-row export took 47.298 ms on 3.13 instead of 92.745. An adaptive mapping example went from 94.176 to 47.690 ms. Each of these changes won all twelve matched blocks on both interpreters. The control without the package changed by about a millisecond or less.

The pattern matters more than the largest ratio. A program that starts an event loop has to load some of those extra modules eventually. Its 3.13 time fell from 97.906 to 89.670 ms. A program explicitly asking for every export took 103.913 ms with eager loading and 108.487 ms with deferred loading. On 3.15 the difference for that task was below a millisecond. A process that lives all day will also pay startup only once.

## Putting the output back in

In the [dashboard trial](../pipeline/accelerated/startup/PACKAGE.md), the checked Python writer produced a full pass in 45.374 ms on CPython 3.13, down from 90.397 ms. On 3.15 the times were 45.643 and 89.146 ms. A short direct script still won the one-pass race. On 3.13 even the checked native writer loaded through its explicit helper took 49.943 ms. It was the previous release's writer. At 32 passes that native path took 69.749 ms, beating the fastest direct control at 80.098 ms.

A separate [supplier calculation](../requests/native/startup/load/RESULTS.md) exposed another cost. A newly copied binary and the same binary reused at its original location need not take the same time to load. On CPython 3.13 a two-update process spent 75.320 ms with a fresh file and the original loader. Reusing one file brought it to 46.766 ms. The [smaller loader](../../docs/prebuilt.md) brought it to 35.823 ms, close to plain Python at 35.629. With 4,096 updates the smaller loader finished in 50.856 ms against 96.180 ms for checked Python.

These experiments count process time with isolated Python interpreters. Package bytecode is absent. Filesystem caches may be warm. They ran on one arm64 Mac. The file comparison cannot tell us which operating system mechanism produced the difference. Build once, measure the whole command and include a direct script in the comparison. For a tiny job that simple script can still be the best answer.
