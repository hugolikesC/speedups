# Smaller executable, method choice and incremental output

Measure a candidate Speedfind command against the original study build, including work usually left outside an algorithm benchmark. The candidate combines the rule chosen by the [selection study](../../choice/PLAN.md) with the first-pass winner for [writing numeric matches](../../output/PLAN.md). Keep the original file and query validation. Check labels and padding before emitting any row, then write output in chunks. A destination failure can leave an incomplete result. All three strategies return exact byte matches regardless of the rule.

## Launch to exit

- Test the [100 earlier project-file requests](../PLAN.md) and the [96 additional generated folder requests](../../choice/PLAN.md) on one Apple Silicon Mac. These are follow-up measurements. The command is not being evaluated on data from users. Include all files and term lists at each size.
- Compare the new command, the original, a build with the new writer but the original matcher, the original two alternative Go implementations, and the earlier Rust Aho–Corasick control. Use the same list and file arguments. Keep the complete JSON response in order, including duplicates and empty rows. Check each output outside the timer against independently computed Python membership. Match the original binary digests.
- Measure five shuffled blocks per job, then repeat with both task and program order reversed. Use a fresh process per observation, restricting Go to one logical processor. Time from launching the program to receiving stdout and waiting for exit. Exclude installing each executable, preparing test files and checking answers. The operating system may keep data and programs in memory. Do not persist an index or cache answers.
- Report sums of per-job medians by size and collection against the original, the writer-only change, and the lowest individual median among the three other Go and Rust searches on each job. Also report per-program totals. A time gain requires 1.10× in both passes for the same group. Report losses. Faster output formatting alone need not shorten a launch.

## Output and peak memory

Use 4,096 queries over 128, 512 and 2,048 file arguments. Repeat the same tiny file and the same term to isolate large answers. In the dense case every bit is set. In the sparse case all are clear. Compare the new command, the change of writer alone and the original command. Write stdout to an ordinary temporary file for each observation. Verify its length and contents before moving to the next run. Record the child's maximum resident set in bytes from wait4 on macOS and elapsed time separately. Include all output writes, exclude reading the result back for validation, and retain failed comparisons. Use the same five blocks and reversed second pass. A reduction in peak memory requires at least 10% in both passes. Repeat the ordinary label, output limit and error tests outside the clock.

This deliberately dense test asks what happens near a limit. It cannot estimate how often typical queries match every file.
