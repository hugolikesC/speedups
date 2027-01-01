# Run an existing integer loop faster

Some functions visit a million positions to add up a predictable price, weight or count. When each term depends only on its position and the function's inputs, we can often add whole stretches at once. The original function stays available for comparison.

[Install Python 0.44.0](first-install.md) · [See the timings](../benchmarks/accelerator/ordinary-loops/analysis/RESULTS.md) · [Read the tests](../tests/test_loops.py)

## Try a timetable

Save this example as a local `.py` file and run it with Python. The first departure is at minute zero. Every fifteenth minute adds one more departure. The two floors tell us whether a departure boundary falls in the current minute.

~~~python
from speedups.loops import accelerate, loop_method


def departures(minutes, interval):
    count = 0
    for minute in range(minutes):
        if minute // interval > (minute - 1) // interval:
            count += 1
    return count


fast = accelerate(departures)
assert fast(720, 15) == departures(720, 15) == 48
if loop_method(fast, 10**15, 2) == "paired":
    assert fast(10**15, 2) == 5 * 10**14
~~~

The guard on the large example matters. If the source is missing or the method says `"original"`, an enormous loop could run for an impractically long time. Code entered interactively normally has no eligible file. Try a modest input first.

You can put `@accelerate` above the function instead. Keep the result of `accelerate(fn)` if you call the same function repeatedly. This reuses the analysis of its source. It never saves an answer. With the decorator, the original is available as `__wrapped__` when a wrapper was created. An unrecognised function may be returned unchanged.

## Count periodic events and add changing amounts

These examples use the same interface in 0.36. A ticket desk opens every fifteen minutes, starting at minute zero. Another desk charges a fixed fee plus a meter reading that advances before each charge.

~~~python
from speedups.loops import accelerate, loop_method


def openings(minutes, period):
    return sum(1 for t in range(minutes) if t % period == 0)


def readings(n, start, step, fee):
    total = 0
    meter = start
    for i in range(n):
        meter += step
        total += fee + meter
    return total


count = accelerate(openings)
bill = accelerate(readings)
assert count(720, 15) == 48
assert bill(1000, 7, 2, 3) == 1000 * 10 + 1000 * 1001
if loop_method(count, 10**15, 10) == "paired":
    assert count(10**15, 10) == 10**14
~~~

For `openings` the quotient jumps whenever another period ends. Counting the jumps gives the answer without visiting every minute. In `readings` the meter on visit i equals `start + (i + 1) * step`. If the update followed the charge, the multiplier would be i instead. A decreasing range can change the value of the index while the number of visits still increases.

- Return a built-in `sum` directly over a generator with one range or two independent ranges. One final filter is allowed. A single range may use a conditional charge instead. Keep the default start value of zero and use the standard `sum` and `range`.
- Or initialise one or two other integer quantities beside the literal total. Update each once per iteration with `+=` or `-=` and a parameter or literal step. The charge can use the values before or after their updates. Up to four unconditional additions or subtractions to the total and one conditional update can be combined.
- A remainder with a positive modulus uses `a - m * (a // m)`. This also works for negative a. A comparison such as `a % m < c` can use two rounded counts. Use a parameter or literal on the right. Equality and inequality against a single residue require `0 <= c < m` for the shortcut. Not every combination of a remainder and a second rounded quantity fits the supported formulas.

A bound such as `-n` computed inside a range, a changing step, a custom summation function or a coefficient outside the formula limits can still select `original`. In the first case, passing a negative starting value as a separate argument can help. The tests include [ordinals, binding and fallback](../tests/test_loop_forms.py).

## Timetables, digit charges, journeys and changing prices

Version 0.37 recognises four more patterns. These are ordinary functions that you can compare on a modest input before trying a large one. Put the definitions in a trusted Python file.

~~~python
from speedups.loops import accelerate, loop_method


def connections(stop, platform_a, platform_b):
    trains = range(0, stop, platform_a)
    buses = range(2, stop, platform_b)
    return sum(minute in buses for minute in trains)


def print_cost(labels, base, start_fee):
    total = 0
    for label in range(labels):
        while label:
            label, digit = divmod(label, base)
            total += start_fee + digit
    return total


def travel(stops, start, links, costs):
    total = 0
    state = start
    for i in range(stops):
        total += costs[state]
        state = links[state]
    return total


def rental(days, cut, before, after):
    total = 0
    for day in range(days):
        rate = before if day < cut else after
        total += (day + 1) * rate
    return total


for fn, args, method in [
    (connections, (9000, 6, 4), "meetings"),
    (print_cost, (900, 10, 2), "digits"),
    (travel, (900, 0, [1, 2, 1], [7, -2, 5]), "walk"),
    (rental, (900, 500, 4, 3), "price"),
]:
    fast = accelerate(fn)
    assert loop_method(fast, *args) == method
    assert fast(*args) == fn(*args)
~~~

The first train that meets a bus arrives at minute 6. The next pairs arrive every 12 minutes. The wrapper checks the overlap and spacing directly. Either timetable can descend. Write each as a built-in `range(start, stop, step)`. Count membership of elements from the first in the second. Some equivalent orders still fall back. Both lengths must fit the interpreter’s length limit and arguments must be plain integers with magnitude below 2⁶³.

For digit charges, label zero contributes nothing. The label 10 in base ten has two digits, so a start fee of 2 gives a charge of 5. The shortcut counts the positions where each digit occurs, removing leading zeros. Use bases 2 through 36 and a polynomial of degree at most three in the digit. An unsuitable base falls back to the original code. Never use a base that prevents your own loop from terminating.

The journey starts by charging 7 and then alternates between −2 and 5. Moving first changes the charge. The wrapper checks both tables on every call, follows the initial route and skips complete cycles. Use plain lists or tuples of equal length, with 1 to 200,000 entries. Both tables need plain integers. Start and successor indices must be nonnegative and in bounds. Each cost must be within ±1,000,000. Do not change tables during a call.

The rental rate is a temporary value. The wrapper finds the integer intervals where the comparison holds. A single comparison can have a quadratic difference, and charges on each branch can be cubic. Supported arithmetic uses addition, subtraction, multiplication and literal powers two and three. Intermediate coefficients are limited to 256 bits. Use a new name for each temporary, then update the total once with `+=` or `-=`.

See the [additional tests](../tests/test_loop_routes.py) for the exact input choices, late errors, changed arguments and examples that run as written.

## Combined calculations

Version 0.39 can follow several changing quantities at once, apply a fixed price after summing rounded units, compare two recurring schedules, charge by a change of category, total decimal digit prices or account for a changing cap on periodic demand. These are specific supported statement sequences. [The tests](../tests/test_loop_series.py) show the exact input forms.

The two displays below advance at different intervals and share a set of labels. A negative offset starts one display before its zero tick. The printing example charges for every printed digit, including one zero digit for the number zero. Save the examples in a trusted local file.

~~~python
from speedups.loops import accelerate, loop_method


def overlap(n, left, right, labels, offset):
    return sum(((i + offset) // left) % labels == (i // right) % labels
               for i in range(n))


def ink(n, first, prices):
    return sum(prices[int(d)] for number in range(first, first + n)
               for d in str(number))


fast = accelerate(overlap)
assert fast(700, 3, 5, 10, -2) == overlap(700, 3, 5, 10, -2)
assert accelerate(ink)(500, 0, [1] * 10) == 1390

# A huge fall-through could run for a long time. Check the method first.
args = (10**15, 1, 10**15, 3, 0)
if loop_method(fast, *args) == "clocks":
    assert fast(*args) == (10**15 + 2) // 3
~~~

- **Schedules** use two positive tick intervals and a common positive number of labels. Compare equality or inequality, with optional integer offsets. The [derivation](../benchmarks/accelerator/ordinary-loops/combinations/schedules/DERIVATION.md) shows how four rounded sums can skip even the joint period. The [tests](../tests/test_loop_schedules.py) include negative offsets and zero divisors.
- **Counters** can change by independent fixed increments after each charge. The amount must reduce to a polynomial of degree at most three in the position. With a final floor division, its numerator must be at most linear and the divisor must be positive. The final transformation of the accumulated total must be linear or constant. Python constructs the range once. If the local loop bound is also a changing counter, a fixed increment can change the price on each iteration without changing the visit count. An increment that depends on a changing counter stays on the ordinary path.
- **Tables** must be plain lists or tuples. Digit prices require exactly ten integers. A first serial must be nonnegative. Successors are valid indices into a table of the same length as the category table. A demand table must match its period. A table can contain at most 200,000 entries. Label, price, change-fee and demand magnitudes are limited to a million. The wrapper checks the current inputs every time. It cannot skip the cost of checking a large table.

## Large coordinates and higher powers

In version 0.41 the calculation called `powers` can sum an integer polynomial even when the first position is large or the charge has degree above three. Save this example in a trusted Python file.

~~~python
from speedups.accelerator import Accelerator
from speedups.loops import loop_method


def squared_error(start, stop, target):
    return sum((x - target)**2 for x in range(start, stop))


engine = Accelerator(verify=True)
small = (10**9, 10**9 + 500, 3)
assert engine.run_loop(squared_error, *small) == squared_error(*small)

large = (10**9, 10**9 + 10**12, 3)
if loop_method(squared_error, *large) == "powers":
    print(engine.run_loop(squared_error, *large))
~~~

The charge is quadratic in the position. When the range starts at a billion, the constant in the shifted square is much larger than a million. The [formula interface](formula.md) still enforces its earlier coefficient limits. The ordinary loop can use a separate calculation.

Use one range or two independent ones. The charge can include signs, addition, subtraction, multiplication, squares and cubes. Products and repeated powers can give a total degree up to twelve. The engine checks intermediate degrees and caps stored coefficients at 2,048 bits. A higher degree, a floor division or a filter can rule out `powers`. The earlier methods still handle some cases with rounding or conditions. As always, a declined call will actually run the supplied function.

Verification uses a table of forward differences from at most thirteen positions on each axis. This checks the arithmetic separately from the power sums. See the [derivation](../benchmarks/accelerator/ordinary-loops/power-sums/DERIVATION.md) and [boundary tests](../tests/test_loop_powers.py).

## When reading the expression costs time

In 0.42 the planner can reuse the tree it built to find the names in a plain sum. A large start or weight can prompt a check for `powers`. A long range by itself does not trigger that check. The planner tests all orientations of a decreasing range and keeps the earlier method if small coefficients might suffice. No new syntax or option is required.

The [matched examples](../benchmarks/accelerator/ordinary-loops/plain-sums/RESULTS.md) start the same range near zero and ten billion positions farther away. On the distant examples 0.41 took 1.28× to 1.34× as long with imports ready. In a fresh process with prepared bytecode the difference fell below 4%. At eight positions an ordinary function call was faster on every example.

Use the wrapper on a representative small input first. Keep existing direct formulas. In a [separate set of 24 programs](../benchmarks/accelerator/ordinary-loops/plain-sums/transfer/RESULTS.md) the wrapper chose the original function every time, even for questions with an arithmetic solution.

## A starting position and a length

Suppose each image uses one byte per pixel. The first image is a square with a side of two million pixels. Each subsequent image adds one pixel per side. How many bytes would the series need? No image buffers have to be allocated to answer the question.

In 0.43, the ordinary sum can use `range(first_side, first_side + count)` directly. Save this example in a trusted Python file. The small comparison checks the loop. The larger calculation runs only if the engine recognises the formula.

~~~python
from speedups.accelerator import Accelerator
from speedups.loops import loop_method


def buffer_bytes(first_side, count):
    return sum(side * side for side in range(first_side, first_side + count))


engine = Accelerator(verify=True)
start = 2_000_000
assert engine.run_loop(buffer_bytes, start, 500) == buffer_bytes(start, 500)

count = 10**12 + 17
if loop_method(buffer_bytes, start, count) == "powers":
    print(engine.run_loop(buffer_bytes, start, count))
~~~

The stop can be `start + span`, `span + start` or `start - span`. Use the same starting parameter or literal in both places. Supply the span as a parameter or integer literal. Steps still use parameters or integer literals. For example, `range(base, base - 12, -3)` visits four positions. A span is a distance, so a stride other than one changes the number of visits. A rectangular sum can use the rule independently on each axis.

For this path the calculated stop must stay between −10¹⁵ and 10¹⁵ inclusive. A stop such as `other + span` does not qualify just because `other` and `start` happen to hold the same integer today. Neither do arbitrary calculations such as `start + 2 * width`. Pass a precomputed span to the function if you already have one.

If an application already uses a short exact formula, preserve it. In the [earlier comparison](../benchmarks/accelerator/ordinary-loops/plain-sums/transfer/RESULTS.md) the buffer calculation already subtracted two sums of squares. It was the straightforward loop used to check that answer which became eligible.

## What qualifies

Use ordinary sequential Python on code you trust. Use plain integers for scalar arguments. Keep the function at the top level of a module. For an ordinary loop without extra counters, use three statements after any docstring.

1. Initialise an integer total with a literal.
2. Loop over a built-in `range` or two independent ranges. Assign simple temporary values if needed. Add or subtract one expression from the total. The final update may be conditional. The one-dimensional case may have an alternative update in an `else`.
3. Return the total.

A bound can be a parameter or integer literal. The stop can also use the [start and span](#a-starting-position-and-a-length) rule. A range can start away from zero, take non-unit steps or count down. The update may use addition, subtraction, products, powers two and three, and supported floor divisions by a positive integer. For the original formula path, costs must reduce to one of the forms in the [formula guide](formula.md). Calls, mutable state, feedback from the running sum, arbitrary conditions and loops that may stop early generally run as written.

`loop_method(fn, *args, **kwargs)` reports the path for **these arguments** without running the function.

| Result | What it does |
| --- | --- |
| `powers` | Sums a polynomial over a range or rectangular grid, including large coordinates. |
| `rounded` | Adds a polynomial, optionally using a rounded quantity. |
| `rate` | Finds where a quadratic comparison changes and adds charges by interval. |
| `paired` | Compares two rounded schedules, as in the timetable. |
| `grid` | Adds contributions from a rectangle clipped by straight lines. |
| `meetings` | Counts shared entries of two integer ranges. |
| `digits` | Adds a charge per digit for the labels in a range. |
| `walk` | Follows a weighted route and skips complete cycles. |
| `price` | Splits a charge that uses one conditional choice. |
| `counters` | Sums charges on several quantities that change by fixed steps. |
| `packs` | Sums whole quantities, then applies a fixed price. |
| `clocks` | Counts equal or unequal readings on two repeating displays. |
| `changes` | Charges for a transition between two labels along a route. |
| `serials` | Prices the decimal representation of consecutive identifiers. |
| `capacity` | Applies one change of limit to periodic demand. |
| `original` | Uses the supplied function. Small inputs also take this path. |

The wrapper checks Python argument binding, the running code, the built-ins `range`, `sum`, `len`, `divmod`, `min`, `int` and `str` where used, integer types, size and divisors. Analysis needs a regular source file of at most 512 KiB and a small function. It checks compiled instructions and constants against the loaded function, including the inner generator. It does not run the file a second time. Except for the timetable rule above, scalar inputs and axis lengths are limited to 10¹⁵ in magnitude. The formula reader has further limits on text, coefficients and degree. An eligible function can therefore take different paths for different arguments.

A shortcut requires more than 384 inner visits or more than 384 outer iterations. For timetables the relevant size is the first timetable after any explicit swap. For the combined calculations the outer count determines eligibility. That cutoff prevents some unnecessary calculations. Analysing source and calling a wrapper still cost time, even when the original runs. Skip wrapping short functions whose inputs stay small.

## A short loop with a large price

When you know the loop is tiny, call it directly. When the count varies, `run_loop` can make its decision on the arguments in the current call. For example, a price of ten billion need not force the engine to read a file just to discover eight visits.

~~~python
from speedups.accelerator import Accelerator
from speedups.loops import loop_method


def tariff(price, n):
    total = 0
    for i in range(n):
        total += price * i
    return total


engine = Accelerator()
price = 10**10
assert engine.run_loop(tariff, price, 8) == tariff(price, 8) == 280_000_000_000
n = 10**12 + 17
if loop_method(tariff, price, n) != "original":
    assert engine.run_loop(tariff, price, n) == price * n * (n - 1) // 2
~~~

Version 0.44 adds a check after the existing small-input test. On recognised CPython builds, the wrapper compares the instructions up to the first loop with three short examples. These initialise a total and optionally copy a parameter into local state. The count must come from a supplied positional argument of exact type `int`, without an assignment to a parameter during setup. With a single loop over `range(n)` and `n <= 384` it can call the function immediately.

This is a way to decline optimisation sooner. It cannot grant an arithmetic shortcut. Keywords, missing arguments, alternative initialisers and unknown instruction layouts still have the existing paths. The extra test applies to `Accelerator.run_loop` on an ordinary function. Calling `loop_method` or `accelerate` first can still read the file. No application code is rewritten and no background task is installed.

## Finding a function in a larger file

Version 0.38 tries to parse just the requested definition when a file contains at least 4,096 bytes and the loaded function has at most 8,192 bytes of instructions. It uses the name, starting line and line information from the running function. A multiline expression can begin at the left margin inside a function. The parser uses the loaded line information before looking for the next definition.

A decorated header, ambiguous strings, special encodings or an unusable excerpt can send the request through the full parser. Both paths require the same match with the loaded code. A stale function that fails this test stays on its original path. The file is still read in full and the 512 KiB limit still applies. The [source tests](../tests/test_loop_excerpt.py) include duplicate names, changed defaults, multiline bodies and a modified generator.

## Using the shared engine

Pass the original function to the [accelerator](accelerator.md).

~~~python
from speedups.accelerator import Accelerator

engine = Accelerator(verify=True)
assert engine.run_loop(departures, 720, interval=15) == 48
~~~

Version 0.40 sometimes knows the answer to the size check before it reads the source. When the available integer arguments, defaults and constants imply that every supported range is short, `run_loop` can call the original immediately. It accounts for the possibility of two ranges. An uncertain case, including a large constant unrelated to the length, can still pay for full analysis. The check is enabled on recognised CPython 3.10 through 3.15 instruction layouts. The decorator sees no arguments at definition time, so it still analyses the function once.

`run_loop` examines the function on each call. Direct mode invokes the function as supplied. Verification checks the selected arithmetic using a second calculation. It does not independently prove that the Python source was translated correctly. Compare the two versions on manageable inputs when adopting a new function. An unsupported operation calls the supplied function only once, including any exception or side effect.

Keep normal Python built-ins and avoid tracing, dynamic code replacement, concurrent mutation, or decorators that change behaviour. This interface is for values and ordinary exceptions. It does not preserve instruction counts, timing, frames or a debugger’s view of execution. Only use trusted functions and files. The fallback can run arbitrary Python supplied by the caller.

## What we observed

In the [single-count comparison](../benchmarks/accelerator/ordinary-loops/single-count/RESULTS.md) the new decision saved 48–52 source analyses among 384 small cases per pass. Mean first-call time with imports ready fell from 106.23–127.41 µs to 71.63–91.16 µs. At size 4,096 it kept the same arithmetic selections and added 0.18–0.45% to elapsed time. On 31 deliberately selected programs with tiny inputs the reduction from launch was below 10% with both prepared and empty bytecode. The [tables](../benchmarks/accelerator/ordinary-loops/single-count/corrected/TABLES.md) distinguish version, group and input.

The [short-span experiment](../benchmarks/accelerator/ordinary-loops/small-spans/RESULTS.md) asks whether a distant start and stop still describe a small loop. On eight visits with distant endpoints it brought the wrapper down to about six microseconds. Direct Python took less than two. This is an experimental preflight outside the installed package.

In the [start and length trial](../benchmarks/accelerator/ordinary-loops/range-lengths/RESULTS.md), the new method applied to all 24 deliberately targeted loops on large inputs. On 24 targeted programs of size 200,000, plain loops took 49.52× to 54.72× as long with imports ready. From launch to exit with prepared bytecode, plain Python took 1.19× to 1.24× as long. With empty bytecode the ratio was 0.9985–1.0252×. At eight items 0.43 took 117–161 µs against 87–117 µs for 0.42 and about 1 µs for a direct call. These results come from one Apple Silicon Mac. Each application-specific formula was much faster than the new engine in memory.

In the [power-sum study](../benchmarks/accelerator/ordinary-loops/power-sums/RESULTS.md), 0.41 matched all 22 answers that 0.40 had declined in 178 large examples. In 24 further programs designed for the method, the plain loops at size 200,000 took 37.76× to 62.62× as long after imports. The advantage shrank to 1.34× to 1.40× from launch with prepared bytecode. Starting with an empty bytecode directory gave no consistent 10% improvement over ordinary Python. Independent specialists won overall. At size eight call the original function directly.

The [small-call study](../benchmarks/accelerator/ordinary-loops/small-calls/RESULTS.md) includes seven sets of 24 functions at size eight. With imports ready, constructing and calling the 0.39 engine took 2.77× to 2.93× as long as in 0.40. Calling the function directly was cheaper on every one of those small jobs. At 100,000, 133 jobs used the same shortcuts as before.

The [0.39 comparison](../benchmarks/accelerator/ordinary-loops/combinations/RESULTS.md) reports 24 questions designed for the six forms, 24 earlier programs that influenced the design and 24 additional questions. At 100,000 positions the wrapper took a shortcut on eight of the last 24. The plain functions as a group took 1.49× to 1.52× as long with imports ready. At 64, trying the wrapper added 105 to 132 microseconds per call on average. The launch comparison covers only the targeted set.

In the [0.38 file-size comparison](../benchmarks/accelerator/ordinary-loops/modules/RESULTS.md), making and using a fresh wrapper in memory took about 1.00 to 1.38 ms per function with 192 KiB of surrounding definitions. The same calls took about 28.85 to 30.13 ms per function under 0.37. Starting a fresh interpreter reduced the advantage. Single-function files showed no consistent improvement.

In the [0.37 comparison](../benchmarks/accelerator/ordinary-loops/routes/RESULTS.md) the plain functions took 2.32× to 4.16× as long at a million positions from launch across two collections of 24. At size eight, plain calls in memory won every comparison. On 24 older varied programs the wrapper recognised seven or eight. On 24 new ones, none qualified. Check your actual call and compare the cost before adopting it.

The [0.36 first-use comparison](../benchmarks/accelerator/ordinary-loops/expressions/RESULTS.md) covers 48 functions chosen for the new arithmetic. At a million positions or 1,600 × 1,200, the original functions took 1.37× to 2.76× as long from process launch. With imports already available the ratios were 99.64× to 204.58× including wrapping. At eight positions or 3 × 4, the plain functions won in aggregate.

On 24 varied functions at 100,000 positions, only three or four took a shortcut depending on the input. The plain functions took 1.10× to 1.15× as long in aggregate in an existing interpreter. With 64 positions, a first attempt cost 54 to 59 microseconds more per call. Those results came from one machine and include four environments for the targeted launches.

### Earlier comparison

On 24 additional examples of supported arithmetic, the large jobs ran 2.00× to 3.15× faster from launch through exit. Each had a million iterations or a 1,600 × 1,200 grid. At 200,000 iterations or 640 × 480, the lowest ratio was 1.098×, just below our 1.10× target. The original functions won on the smallest mix in all four launch settings. With the interpreter and imports ready, the large loops took 207.2× and 175.8× as long as creating the wrapper and calling it once.

In a [wider test of 24 everyday tasks](../benchmarks/accelerator/ordinary-loops/broader/RESULTS.md), only one took a shortcut on both sets of large inputs. The rest included word counts, path traversal, inventory changes and list operations. The wrapper did not give a consistent gain across this mix.

The [first version](../benchmarks/accelerator/ordinary-loops/RESULTS.md) and the [follow-up](../benchmarks/accelerator/ordinary-loops/analysis/RESULTS.md) separate development examples from a further set written for the four supported calculations. The measurements cover one Apple Silicon Mac running CPython 3.13 and 3.15. The operating system could keep files in memory. They cannot tell you how often functions in a different program will qualify.
