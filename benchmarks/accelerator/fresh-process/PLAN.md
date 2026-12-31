# First execution of a complete batch

Can the same command avoid large amounts of work across unrelated problems on its very first invocation? A batch gives the program many independent questions at once. It may combine those questions, build temporary structures, process them in another order and discard everything before exit. The answer for every question must be exact.

This study tests four finite operations in one command. A gain here would not imply faster arbitrary programs, single queries, other computers or hosted models. A single slower job disproves a claim that the command is faster on every job in the tested set.

## Tasks and methods

See the [complete format](FORMAT.md). RECT asks for weighted totals on a window and a key range. TEXT asks how often a byte string occurs in part of a larger string. PATH asks whether one vertex can reach another. SPAN asks for the extremes and total on a range.

1. Develop independent algorithms and check them against simple implementations. Compare groupings, sweeps, binary search, bit sets, graphs of components, searches and shared range indexes. Expose losing methods and correctness failures. Use development data for debugging, selecting a method and setting thresholds.
2. Freeze the candidates, selection rules, comparator list, input generators, order and timing protocol in a public commit before measuring the confirmation sample. Use new seeds there. Separate familiar applications with new draws from additional generators that were unseen during development.
3. Measure whole commands in new processes, including the runtime, opening the input, parsing, method selection, all preprocessing, computing answers, writing stdout and process exit. The parent starts the clock before creating the child and stops it after collecting the bytes and exit status. Verify the entire byte stream outside the clock. Do not reuse child processes or application state. No tuning runs on the incoming job. Building binaries, installing software and creating inputs are separate costs. Disk pages and executable pages can be resident in the operating system.
4. Give the contenders the same file and require the same binary answer. Use independent direct Python and compiled controls and include a stronger indexed or grouped baseline for each family. A comparison with the same compiled reader and writer isolates algorithm choice. Report the direct comparison separately. Any failed answer disqualifies that implementation on the affected workload. Keep timeouts and errors visible.
5. Include small batches and large ones, weak sharing and strong sharing. Work on real local documents uses only the project's public fixtures. File contents and permissions outside the public sources do not enter any published sample.

## What would qualify?

A job's ratio is the control's median elapsed time divided by the candidate's. Report the minimum, median and counts of wins and losses, as well as ratios of summed job medians. Give each family a separate row. Include each job's fastest competing method picked after measurement as a demanding reference. A program cannot use that hindsight to make a live decision.

Call a gain large on a job only at **10× or above**. Reserve a broad result for at least **2× in each family's total**, against the fastest fixed eligible control for that family, in both confirmation passes. Require **zero losses** against the per-job best control in both passes for an across-the-board improvement on this test. We will publish misses and the slowest cases. No one of these tests can establish a universal speedup.
