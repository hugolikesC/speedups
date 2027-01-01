# Does a faster launch help unrelated commands on the first call?

Freeze the test before measuring the two methods. A small preliminary check with four commands suggested that process creation itself might matter. It used a different configuration. This trial compares two paths with descriptor isolation, closed input, an absolute executable, separate output channels and no shell.

Keep all 24 jobs in each environment. Use 16 macOS utilities, four Python programs and four accepted FirstStep 0.3.0 commands. Use two sizes of the deterministic input and reverse both case and method order on pass two. Use CPython 3.10, 3.13 and 3.15 on the same ARM64 Mac. These are known tasks, not a blind test. Test five shuffled pairs per task and turn with seed 982177. Run one interpreter per observation. No per-job method selection. Abort on any change to the exit status or either output stream.

The first clock starts immediately before importing the launcher. It includes creating and waiting for the child, the work itself and collecting both outputs. Both methods receive the same arguments, data on disk and prepared search path. Each child executes in a fresh process. Program installation, building the extension and generating the input are outside the clock. OS file caches may be warm. Also record import, the first call after import, and wall time around the entire parent process including its interpreter launch and result transfer.

Divide sums of per-job medians for standard by native. Above one favors native. For each interpreter, call an improvement broad on this panel only if the ratio exceeds 1.25 twice, at least 18 of 24 jobs win twice and each of the three families clears 1.05 on both turns. Apply the same rule separately to first answer, first call alone and whole process. Include every loss. Show counts above twice and ten times in both turns.

This comparison tests trusted, bounded commands that fit a narrower interface than the standard library. It cannot show that all child processes, parent configurations or operating systems get faster.
