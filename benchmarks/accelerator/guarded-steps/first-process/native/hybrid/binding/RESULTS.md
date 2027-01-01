# A faster first Python call to StepFast

**Changing the binding cut the first eight-step answer from 5.54–5.74 ms to 1.03–1.05 ms.** All 54 programs improved against the previous interface on both passes. Exactly 45 cleared 5× twice, meeting the [primary test](PLAN.md). At a million steps first-use time fell by 43% on both passes. The second target was a reduction of at least 20%.

[Try it](README.md) · [4,000-character account](SUMMARY.md) · [Tables](TABLES.md) · [Records](measurements) · [C source](binding.c)

## What changed

The extension imports directly into CPython and calls the same [StepFast library](../lib.rs) as the original [ctypes interface](../stepfast.py). Both use the same inputs and output format. Each observation uses one new interpreter and a first call to an installed library. The shared library has the same SHA-256 digest as the one used in [the original study](../TABLES.md). No application-specific result, code, or persistent process is available.

| Measurement | Updates | Original ms | Direct ms | Original / direct, passes 1 and 2 |
| --- | ---: | ---: | ---: | --- |
| Import and load | 8 | 5.46–5.67 | 0.97–0.99 | 5.53×, 5.85× |
| First answer including import | 8 | 5.54–5.74 | 1.03–1.05 | 5.25×, 5.55× |
| Whole Python command | 8 | 38.62–39.39 | 33.88–34.07 | 1.14×, 1.16× |
| First calculation after import | 1,000,000 | 4.88–5.14 | 4.92–5.14 | 0.99×, 1.00× |
| First answer including import | 1,000,000 | 10.49–10.85 | 5.95–6.13 | 1.76×, 1.77× |
| Whole Python command | 1,000,000 | 55.70–56.52 | 49.81–51.96 | 1.12×, 1.09× |

The table gives means of the medians of three measurements per job. Each first answer is taken as one complete observation. A median of sums need not equal a sum of medians. The nearly identical million-step times after import argue that the saving comes from reducing setup. At this length only 29 of 54 complete Python commands beat the previous route on both passes. The outer clock includes process and interpreter startup, script loading and exit.

## Which route to use

When an existing Python program already has a good solution, time that first. The direct binding lost to the better ready Python method on all 54 eight-step jobs. At a million steps it beat the literal Python loop on every file, by 29.90–30.46× in total. Substituting the faster of the literal loop and the supplied solution for each job gives 12.61–12.91× overall but only 23 of 54 individual wins on both passes. Nineteen cleared 10× twice. The largest loss was about 1,641× against a very short Python calculation.

These are 54 familiar synthetic programs on one Apple Silicon Mac, CPython 3.15.3. Both interfaces also passed correctness and concurrency tests on CPython 3.10 through 3.15. Only the 3.15.3 timings are represented in this study. No clean-machine installation cost or operating system cache flush is included.

## Check the evidence

From a trusted checkout, use `python3 -IBS -bb audit.py verify` to re-evaluate the ordinary loop and the independent Python solution and check the schedules, sources, observations and tables. Use `audit.py tables` for a faster structural check. The [instructions](README.md) cover a new build, both interfaces and a new timing run in a separate directory.
