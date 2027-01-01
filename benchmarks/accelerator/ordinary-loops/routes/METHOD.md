# What each comparison includes

## Reading the function

The [candidate hashes](candidate.sha256) use the package paths from [version 0.37.0](https://github.com/hugolikesC/speedups/tree/v0.37.0). For a replay from a newer checkout, [the verifier](audit.py) maps those names to [the frozen reader](../release037) and unchanged shared modules. This keeps the original manifest intact. To use a standalone checksum tool against the original paths, check out that tag first.

Each application comes from [the same four families](REFERENCES.md). The two collections have different functions. Both compare Python's ordinary answer with a newly created wrapper called exactly once. In the second collection, R loops over its second timetable and tests the first. That equivalent order did not match this version of the reader. It remains an ordinary loop on every input. No program was rewritten to qualify. Every timing includes that fallback.

The [application checks](check_routes.py) use the ordinary implementation and an independent small calculation at sizes 0, 1, 3, 8, 63, 384, 385, 777 and 1,999. For every workload and five seeds, they also ask for 10¹² + 17 and 10¹⁵ positions. At those two sizes the ordinary loop could be impractical. The driver checks the actual method before calling the wrapper, records declined requests without executing the slow path, and compares each accepted result with two calculations. One is the [application-specific reference](REFERENCES.md). The other uses the library’s independent verification mode. Neither comparison is a proof over all possible functions.

For a timetable, the wrapper computes the first common event and the distance between matches. The second calculation counts jumps in a pair of floor sums. The digit calculation counts full cycles in each position and removes leading zeros. The check works from the most significant digit and appends one digit at a time. Walks use the existing cycle calculation and an independent check by doubling the number of transitions. For a temporary price, both branches are bounded polynomials. One solver locates integer intervals and sums powers. The other finds the transitions by bisection and sums finite differences.

## Unusual inputs

The first [24 sets](cases) were written from the proposed interface. Another [24 reviews](review) test the actual reader. Each case runs first on the ordinary function. The driver compares exact result types, values, exception classes and final inputs for the wrapper and the verifying engine using a fresh copy each time. It checks the normal cutoff and repeats with the cutoff reduced to zero. A small cutoff only changes which shortcuts the tests exercise. It is not used in production measurements. The [unit suite](../../../../tests/test_loop_routes.py) includes mutable tables, custom indexing, changed built-ins and code replacement.

## Clocks

The [measurement program](measure.py) shuffles three pairs of calls or launches within each job and shuffles the jobs. Pass two reverses both orders and changes the seed. The length parameter is 8, 200,000 or 1,000,000. A timetable’s actual number of departures can differ from that parameter. Each size uses all 24 applications in each collection. Preflight and result checks are outside the clock.

- In memory, both functions and their modules are available. A new wrapper must inspect the source and perform the calculation on each timed call. Timing this work after creating a wrapper would exclude the first-use cost.
- In a launch, each measurement starts a new isolated Python interpreter with site loading disabled. Time starts before process creation and ends when the process exits and the parent has collected the output. It includes importing the workload, reading the generated arguments from JSON, importing the wrapper when requested, computing and printing the result. Inputs are encoded before timing. The empty directory forbids bytecode writes. The prepared directory is populated separately. The operating system can retain file pages.
- In the [older varied programs](varied.py) all three methods run in an existing process. Each problem uses seven shuffled blocks of ordinary, 0.36 and new first calls. Both passes retain the original sizes and seeds. This comparison revisits known inputs.

There are 6,912 timed launches and 3,456 in-process measurements on targeted examples, plus 4,032 timed calls on the earlier varied programs. The [measurement logs](measurements) store the input and source digests, selected path, answer and nanoseconds in reproducible order. The [audit](audit.py) rebuilds job tags, checks source identity, recomputes answers and compares the measurement tables. It does not repeat the original machine timings. The experiment excludes installation, fixture generation and quality checks.

## Reproduce

Run these commands from the repository root with Python 3.10 or newer.

~~~sh
study=benchmarks/accelerator/ordinary-loops/routes
python3 -IBS -bb "$study/check_routes.py"
python3 -IBS -bb "$study/audit.py" verify
~~~

To collect a new sample, use a fresh destination and repeat with both interpreters. The three boundaries share one driver. Each pass writes a separate file. Use a clean checkout of the release for a like-for-like comparison.

~~~sh
out=$(mktemp -d)
for pass in 1 2
do
  for py in python3.13 python3.15
  do
    "$py" -IBS -bb "$study/measure.py" --turn "$pass" --dest "$out"
    "$py" -IBS -bb "$study/varied.py" --turn "$pass" --dest "$out"
  done
done
~~~
