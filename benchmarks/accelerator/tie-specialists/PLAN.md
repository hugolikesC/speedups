# How much does knowledge of a data format help with sorting?

Compare one general ranking method with a different specialist written for each of 99 familiar applications. The developers saw their own generators. These are new inputs for known tasks. There is no new holdout or selection of a winning method. The comparison is descriptive.

## Inputs and answers

Use the [earlier applications](../ties/PLAN.md) from both parts of that study, A through CU in spreadsheet order. For zero-based application number `j`, call `make(2048, 73510 + j)`. Replace its usual request with two jobs on the same rows. Ask for all rows and the first 16. Run the full order first for even numbers and the short request first for odd numbers.

The reference sorts positions by primary value, secondary value and input position, then takes the requested prefix. Each result must be a plain tuple containing exactly the original objects at those positions in that order. Include ties at the boundary. Check every timed answer after the clock stops.

- **Pairs** sorts using both fields for each row. **Buckets** groups rows by the first key and resolves ties in groups needed for the answer. Both come from the same [controls](../ties/controls.py).
- **Portable** calls `speedups.order.rank_once`. **Native** calls `speedups.order.rank_bundled`. Both use the installed 0.22.0 package. Check the installed Python file against [the source](../../../speedups/order.py) and the loaded extension against the matching [Chains build](../native-ties/PLAN.md).
- **Specialist** calls `rank` from `entries/CODE.py`. It may use the schema and the meaning of the keys to compute them directly. It must also work on reordered, repeated and combined valid rows. It may not rely on a particular seed, frequency, row count or input order. Each application contributes one implementation. Its development cost is outside the clock.

Check the applications before freezing. Reject wrong results, callback counts above one per occurrence and any callback on a zero limit. Aliases share a measurable budget equal to their multiplicity. Also check that Buckets, Portable and Native request the second key exactly for members of non-singleton groups intersecting the answer. A specialist may access a field without calling the supplied function. Its callback count alone cannot measure work saved.

Extra probes cover empty input, a singleton, a reversed slice, a shuffled mixture of two generated batches, repeated references and a distinct copy. Limits include zero, one, intermediate requests, the full input and `10**100`. Record any exclusion with its exact code and reason before measuring. The same exclusions apply on both builds and both requests. Keep all recorded observations and disclose any interrupted collection.

## Clock and order

Use separate processes for verification and measurement on CPython 3.13 and 3.15. In each measurement process, load the methods, generate the input and recover the expected references from the frozen positions. Do no pilot ranking. Each observation is a single independent call timed with `perf_counter_ns`. Include validation inside the function, calls to keys, temporary grouping and construction of the returned tuple. Leave normal garbage collection enabled. Start immediately before invocation and stop as soon as the function returns.

Interpreter startup, installation, module loading, input generation, reference checks and disposal of the returned tuple are separate. The interpreter, allocator, parsers and hardware can warm up across calls. Do not save rankings or reuse answers. This tests one call on rows in memory. It does not measure cold launches.

For each job seed `random.Random` with `225011 + 2*j + (1 if prefix else 0)`. Shuffle a fresh list of Pairs, Buckets, Portable, Native and Specialist. Run its five cyclic left rotations including the original order. Repeat with a fresh list and the same advancing generator. Each method occupies each position twice in ten rounds. Use the same locked schedules on both builds.

For each build and request compare the sum of within-job median times with Native. Compute ratios from the sums, counting job wins and losses separately. Show all job medians. A ratio above one favors the named method. Dividing by the sum for Specialist compares a collection of tailored implementations with one shared implementation. The observations cannot isolate the effect of using C or of skipping key calls.

## Reproduction

From this directory, with trusted reviewed files, use the following steps. Choose a new copy for collecting results. Existing jobs and timing recordings are protected from overwriting. For any necessary exclusion supply `--exclude CODE=reason` to both check and freeze.

```sh
python3 -IBS contest.py check
python3 -IBS contest.py freeze
"$PY313" -IB contest.py rehearse
"$PY315" -IB contest.py rehearse
```

Set `PY313` and `PY315` to interpreters with matching bundled wheels. Rehearsal verifies the native callback counts and outputs without timing. Commit the plan, source files, reviewed entries and `jobs.json` before collecting timings.

```sh
"$PY313" -IB contest.py trial
"$PY315" -IB contest.py trial
python3 -IBS tables.py > RESULTS.md
```

To check the published records offline using Python 3.10 or later, run the following commands. Verification repeats the source-only checks, regenerates the schedules, input and key digests and reference positions, checks the timing files and rebuilds the tables. No wheel is needed. The recorded native identity and expected call counts can be checked this way. Running the extension itself requires rehearsal.

```sh
python3 -IBS contest.py verify
python3 -IBS tables.py --check RESULTS.md
```
