# Four shortcuts and a test that found none

A train leaves every six minutes starting at minute zero. A bus leaves every four minutes starting at minute two. How often can passengers board either at the same time? One ordinary Python answer builds two ranges and tests each train departure against the bus schedule. The first match is minute six. Every twelve minutes another pair lines up. In a window of 900 minutes, with the end excluded, that gives 75 matches. A window a trillion times longer still only needs the first match, the spacing and the endpoints.

[Speedups 0.37](https://github.com/hugolikesC/speedups/releases/tag/v0.37.0) recognises that calculation in an existing Python function. The same wrapper can count the costs of printed digits, follow a repeating route with a cost per stop and sum a changing price stored in a temporary variable. Each calculation uses the current arguments. The first caller pays for reading the function, matching the loaded code and checking the inputs. No timing history or stored answer is required.

## The price of trying

The [first collection](applications) has six examples per family. At a size of one million the plain programs took 2.45 to 2.85 times as long from process launch with an empty bytecode directory and 4.02 to 4.16 times as long with prepared bytecode. The [second collection](transfer) uses different ways to write those calculations. Its ratios were 2.32 to 2.66 and 3.65 to 4.05. The clocks included interpreter startup, the input, calculation, output and exit. Installation was outside the clock. The operating system could have retained file pages.

With imports already available the plain programs took 327 to 402 times as long in the first collection. The second collection fell to 59 to 69 times. One program walks the second timetable and tests the first. The wrapper only recognises the opposite order. That one [ordinary loop](transfer/R/workload.py) still has to finish and its time counts against the total. A million-step miss matters when the other answers are cheap.

At eight positions all 48 plain functions won in memory on both seeds and both Python versions. Across the 48 jobs a typical plain call took less than one microsecond. Making a fresh attempt averaged 282 to 318 microseconds. The [timing tables](TABLES.md) include 6,912 launches and 7,488 calls in running interpreters on one Apple Silicon Mac. They show the weakest case beside each group.

## How far does it reach?

The older set of 24 varied applications helped guide development. At 100,000 positions the previous wrapper found a shortcut in three or four of those programs. The new one found seven or eight. Aggregate time for the ordinary functions was 1.30 to 1.38 times the cost of trying the new wrapper. Those gains came from known programs.

In a [fresh set of 24 everyday questions](../field/PLAN.md) the new wrapper took the ordinary path every time. One example follows a network but counts a move only if the next rail differs from the last. A cost per stop is a different calculation. Another adds the price of digits from strings and a price list. The digit shortcut expects arithmetic on the digits of an integer. Equivalent ideas can look very different in a program.

Check the method on the arguments you intend to use. For small examples compare the original answer with the wrapper. For enormous ranges check the method first, since the original loop may be impractical. Out of 480 very large checks, 470 shortcuts agreed with both independent calculations. The remaining ten declined the shortcut. The [guide](../../../../docs/loops.md) shows how to test a choice without starting a long computation.

The [separate checks](METHOD.md) also compare what happens when a call fails. In 1,364 examples, 297 ordinary calls raised exceptions. The wrapper kept their exception classes. A changed built-in, an invalid index or a number of the wrong type should leave the original function responsible for its own behaviour.
