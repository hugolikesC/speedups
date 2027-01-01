# Speeding up a loop on its first call

Consider a transport company that wants a count of departures over a very long timetable. One implementation visits each minute and asks whether the departure number changed. A division can tell you the same thing for a simple schedule. A more interesting version asks how often two schedules differ, possibly with separate shifts and rounding. Getting that calculation right by hand is harder. Our question was whether software could spot the shortcut in the existing Python function.

The [wrapper](../../../docs/loops.md) leaves the source file alone. You pass it a function or put `@accelerate` above the definition. It examines a small part of Python, checks that the source matches the code in memory and looks for an integer total. A plain loop can carry a changing rate, a charge for complete packs or a comparison between two rounded positions. A double loop can add up all the points on an allowed portion of a grid. The user keeps the original code and can compare answers directly.

## Where the first attempt fell short

We started with 24 examples and measured the next 24 independently written examples. On the two larger sizes, [the initial version](RESULTS.md) selected arithmetic for 23 functions. The last counted down from a high starting point. When the reader expanded its expression, a constant grew too large for the method. The wrapper correctly called the original. A single ordinary loop among 23 accelerated ones can account for most of the remaining time.

There was a second cost. Reading a function for the first time can load parts of Python that its original author never needed. Even if the answer takes very little arithmetic, starting the interpreter and loading those modules still appear on the clock. For someone opening a terminal to get one answer, a large saving after the imports may translate into a small saving overall.

## What changed

The revised reader uses a smaller set of Python's syntax facilities. It can also visit the terms of a descending sum from the low end. This works for independent additions of exact integers. It would be unsafe to change the order of updates that read the running total or perform a visible action. The reader rejects those cases. It also checks argument types, the identity of the built-in range and divisors in local expressions, even when the assigned value never appears in the final answer.

We set aside 24 further functions. Each family supplied six. The [follow-up](analysis/RESULTS.md) included every function on that set, plus the earlier examples used during development. It recorded 2,448 calls within Python and 3,456 separate process launches. We timed three shuffled runs per comparison on one Python version, then reversed the order on the other version. The launch test paid for the interpreter, loading the program, reading inputs, analysis, calculation, writing the answer and exit.

## How much was saved

All 24 large functions qualified. With Python and imports ready, the mean of their individual median times fell from 138.25 to 0.67 milliseconds in one pass and from 118.59 to 0.67 in the other. That includes making the wrapper on each call. Starting a new process reduced those ratios to between 2.00 and 3.15. The files could remain in memory. We used the same Apple Silicon Mac throughout.

With 200,000 positions or a 640 by 480 grid, the lowest launch ratio was 1.098. That narrowly missed our requirement of at least 1.10 in every setting. Small jobs paid for analysis and still ran their original loops. The plain functions won every small comparison inside Python.

Before trying an enormous input, use `loop_method` on the exact arguments. If the answer is `original`, expect the ordinary loop to run. Check a few modest examples either way. Always time your own inputs. The trials tell us what happens when a problem fits this style of arithmetic. Estimating how often that happens in a wider range of software needs a different experiment.
