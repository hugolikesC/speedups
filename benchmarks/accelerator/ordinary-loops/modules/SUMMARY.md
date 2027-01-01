# Why read the other functions?

A Python file contains a short timetable calculation and hundreds of other definitions. The program has already imported the file. How much of it should an accelerator read before answering a single question about two departure times?

Version 0.37 read the whole source file and built a syntax tree for every definition. It needed to find the right function, then check that the text still described the code Python had loaded. That check matters. A file can change after import. Two functions can share a name. An ordinary string can contain what looks like a perfectly valid example. The cost of parsing everything around the timetable could outweigh the calculation itself.

[Version 0.38](https://github.com/hugolikesC/speedups/releases/tag/v0.38.0) still reads the file. On larger modules it can build a syntax tree for just the function it needs. The loaded code gives the name and starting line. It also gives a lower bound on how far the body extends. A line beginning at the left margin might belong to a multiline expression. Stopping at that line could leave out the expression that computes the answer.

## A quick reader can find the wrong thing

The first [timing screen](SCREENING.md) totalled 21,600 samples. Every candidate saw the same generated files, with the target at different positions. The six quickest readers all had a problem. In a [separate exercise](EXCERPTS.md) each selected a plausible definition where the full parser said there was no such top-level function. Thirteen of the 24 candidates made this mistake at least once.

The selected reader checks the surrounding text and declines ambiguous cases. On 235 reserved requests it found 106 exact definitions and correctly declined 109 absences. It left 20 requests to the full parser. None of its accepted excerpts was misplaced. These were tests of locating the function. Each actual shortcut still has to pass the checks on the loaded instructions, nested code, constants, names and current arguments.

## What reaches the first answer?

The [full comparison](RESULTS.md) uses 24 functions from an earlier study, each at 200,000 positions. Every sample starts with an ordinary function. The clock charges for making a wrapper from scratch and calling it once. Both versions picked the same arithmetic, including one ordinary loop that neither could replace.

With 192 KiB of other definitions in the file, the old version averaged about 29 to 30 milliseconds per function in an existing interpreter. The new one averaged about 1.00 to 1.38 milliseconds. Dividing the sums of per-function medians gives ratios of 21.79 to 28.97 across four runs. With 16 KiB around the function the range was 4.40 to 4.88. With the function alone there was no consistent gain.

Launching a new Python process tells a different story. On the largest modules the old version took 1.21 to 1.24 times as long with empty bytecode directories and 1.52 to 1.63 times as long with prepared bytecode. Python still has to start and import the module. It still takes time to read input and print an answer. For the middle size neither launch condition reached the required ratio of 1.10 in both passes.

## Where this helps

An application with imports ready and a large source file can benefit on the first call. A tiny script has very little neighbouring code to skip. The [tables](TABLES.md) show the comparison with ordinary Python too. On the largest files with empty bytecode, calling the original functions from launch took 1.13 to 1.16 times as long as using the new wrapper. The larger headline ratio compares two versions of the wrapper after imports.

The 5,184 launches and 2,592 calls in running interpreters used CPython 3.13 and 3.15 on one Apple Silicon Mac. The second pass changed the inputs, the nearby definitions and the order of the tests. The surrounding source was generated from existing examples. A large file full of similar definitions cannot stand in for every real application.
