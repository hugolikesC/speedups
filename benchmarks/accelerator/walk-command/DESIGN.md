# What does it cost to read and follow a route?

The [Python comparison](../workflow-steps/RESULTS.md) skipped many steps when routes repeated. A caller often begins with a file. This experiment selects a reader and a solver independently and measures the cost of a full command on previously unseen routes.

Use a JSON array of three arrays giving successors, signed departure costs and query pairs. The [Python problem description](../workflow-steps/README.md) gives the meaning and integer limits. Use no more than 16 MiB in plain decimal JSON. The output is a compact JSON array of destination and signed total pairs. Large totals need exact integers.

## Development

Choose among twelve exact arithmetic methods and twelve file readers. Use 24 published applications at four scales with seed 521183 plus application index. The triples give state count, query count and maximum length. The four triples are (16, 1, 8), (2,048, 1, 10¹⁵), (2,048, 128, 4,096), (4,096, 512, 10¹⁵). For each job use five shuffled blocks of all 24 methods. Compare the readers on prepared compact JSON in memory and the solvers on already loaded arrays. Time all per-call setup in each phase. Verify every returned value outside the timed section.

Test each parser against valid and invalid examples. Test all solvers with the same transition doubling calculation used in the Python study. Check all available authored tests, signed totals past 64 bits, self-loops, disconnected components and repeated starts. Repair defects before ranking. Pick the smallest sum of the 96 job medians in each group and break ties alphabetically. Record the source, the 11,520 development calls and a fingerprint for 24 new applications before opening those programs.

## Complete commands

Use all 24 new applications and the familiar programs with different seeds. Test (24, 3, 6), (8,192, 1, 10¹⁵), (4,096, 128, 16,384) and (8,192, 1,024, 10¹⁵). Include the launch, reading, result construction, capture and process exit. Exclude software installation, compilation, input preparation and answer checks. The operating system may cache pages.

A is the selected native command. B uses the selected reader and second general solver. P is the installed [Python 0.27.0 package](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0). D walks one step at a time in Python, only for the short and 16,384-step groups. X is a Go specialist on each familiar application and shares a binary with B. Use five shuffled blocks per job and switch CPython from 3.13 to 3.15 on pass two, reversing both orders. This makes 7,680 process launches on one Apple Silicon Mac. For every group and rival, report the ratio of sums of job medians and individual losses. Require a total ratio of at least two in both passes and no job with a loss exceeding 10% for a consistent win. A compiled result against Python includes both language and startup differences.
