# Sorting at the cutoff

These three follow-ups revisit two synthetic applications from the [earlier confirmation](../ties/PLAN.md) with their original seeds. The earlier results are known. The purpose is to test specific explanations on those inputs. The experiment has no winner selection, tuning, new holdout or performance threshold.

Use [Pairs and Buckets](../ties/controls.py) and the installed 0.22.0 package’s [rank_bundled](../../../speedups/order.py), called Native. Verify the installed Python file against the source and the loaded extension against the registered [Chains build](../native-ties/PLAN.md) on CPython 3.13 and 3.15. Pairs evaluates both fields of every row. Buckets and Native can skip second keys for singletons and entire groups beyond the requested prefix.

## Seven jobs

- [CW](../ties/updates/CW.json) asks for 408, 409 and 412 rows of the [lamp catalogue](../ties/cases/confirmation/BZ.py) in jobs L408, L409 and L412. Generate 4,096 rows once with seed 604578. Each of 1,024 colours has four lamps. The first 102 colours fill 408 places. The next four lamps all compete for place 409. The shorter two tie, so arrival order matters. Expect exactly 408, 412 and 412 calls to the second key for both selective methods.
- [CX](../ties/updates/CX.json) reuses L409 and adds L8 and L64. Keep the same objects, limit and answers. Instead of simply returning the arm length, start with that value and subtract it from 800, then subtract the new value from 800, for a total of eight or 64 such steps. Verify equality inside the function and return the original value. This synthetic work includes the loop and check. Compare how the ratios against Pairs and Buckets change as the cost per call rises.
- [CZ](../ties/updates/CZ.json) asks for 409 of the 4,096 [cabinet rails](../ties/cases/confirmation/BT.py) generated with seed 604572. Equal keeps one cut length. Split shortens the rails with ticket numbers 1 through 256 by one millimetre. Keep the tickets, quantities, labels, shuffle and tie rules unchanged. The first 256 places go to the shorter group. The other 153 come from the remaining 3,840 rows. Both jobs require all 4,096 labels. Compare the Native time minus Buckets time in each job.

## Checks and timing

Verify the original inputs, keys and 409-position outputs against the old digests. Independently reconstruct the ordering from the row fields, including the original position as the final tie-breaker. Before and after timing, check the identity of every result row and count callbacks per object outside the clock. During timing check every returned tuple by identity and order after stopping the clock.

Interleave all seven jobs in each of 42 rounds. Enumerate the six permutations of Pairs, Buckets and Native, and the seven cyclic left shifts of the jobs in the order above. Reverse the job list before shifting for odd zero-based permutation indices. Shuffle the 42 combinations with seed 280713. Within one round use the same method order for all seven jobs. Every job-method combination occupies each of 21 absolute positions twice. Retain all observations.

Use one process per build on the same Apple Silicon Mac. Start `perf_counter_ns` just before each method call and stop after it returns its complete tuple. Keep normal garbage collection enabled. Modules and data are already in memory. Input generation, checks, imports, installation and disposal of the answer fall outside the clock. Earlier checks can warm the interpreter and hardware.

Report the median time per job and method, wins, ties, losses and the median within-round ratios of each control time to Native time. For CX take the median of the within-round differences in ratios relative to L409. For CZ calculate both time gaps and their difference within each round, then report the three medians. These paired changes can differ from differences of separate medians.

## Reproduce

Use a fresh output directory containing the same source files at their original relative paths. The driver refuses to overwrite existing recordings. Set `PY313` and `PY315` to the matching interpreters with the bundled wheels installed. Freeze the input, source and answer hashes and the full schedule and commit the plan, code and `jobs.json` before timing.

```sh
python3 -IBS boundary.py freeze
"$PY313" -IB boundary.py check
"$PY315" -IB boundary.py check
"$PY313" -IB boundary.py trial
"$PY315" -IB boundary.py trial
python3 -IBS boundary.py tables > RESULTS.md
python3 -IBS boundary.py verify
```

For offline verification of existing records, run just the last command using Python 3.10 or later. It regenerates the cases and schedules, checks both portable controls and the expected work, validates the source and timing fingerprints and rebuilds the table bytes. Running the compiled method again requires the matching wheel. A successful replay cannot authenticate the original clock.
