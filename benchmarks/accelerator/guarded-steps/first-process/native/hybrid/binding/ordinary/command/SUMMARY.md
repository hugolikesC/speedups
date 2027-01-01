# How much time does starting Python cost a single answer?

A function that takes a million steps to calculate one answer can justify some work up front. A function that runs eight steps rarely can. Our first translator read an ordinary Python range loop, turned it into a state update and used a native engine to answer the question. On very short jobs the translation could take longer than the original calculation. We kept the same engine and moved the reader into a standalone Rust executable called LoopRun.

The caller names the file, function and integer arguments. The command parses one isolated function. It runs scalar assignments once, determines the length of the range and identifies the values that can change. These form the state. The engine can prove that a block of steps follows a checked arithmetic rule or an exact cycle. If the search ends without finishing, it compiles the remaining steps and continues from the state it has reached. It prints the answer and exits. The next request starts over.

## New files and two questions

We used twelve programs to build the command and held twelve more back. A separate contributor wrote the new problems with two solutions each. We published the plan, code and a commitment to the file list before opening them. They are synthetic problems written for the restricted language. Each timing starts a new process. Installation of generic tools is excluded. The system may have file pages in memory.

At a million steps the first question was whether the earlier installed translator took over twice as long in total on both passes, with nine or more repeated wins. Every new file improved twice on both systems. The Mac cleared the threshold with ratios of 2.30 and 2.37. The Linux guest reached 1.83 and 1.79. The same change can save enough time to matter while missing a specific numerical target.

The second question used the faster of two Python solutions for each job, allowing a better algorithm. We required a ratio above ten overall and on at least eight of the twelve files, twice. On the Mac, Python took 6.37 and 7.28 times as long and only one file cleared tenfold twice. On Debian it took 15.99 and 15.00 times as long. Exactly eight cleared tenfold twice. Ten beat the better Python command on both inputs.

## Why the result varies

On a forestry simulation with dry years and a harvest threshold, LoopRun proved 999,921 of one million steps on both passes. A pressure monitor skipped none, yet ran at least 12.42 times as fast as the better Python command on the Mac and 38.45 times as fast on Linux. In a royalty calculation a short formula can count complete 37-day periods. LoopRun ran every day and took up to 1.59 times as long as that Python solution on Debian.

At eight steps all 24 programs across both sets beat their better Python commands twice on both systems. On the new set the mean of per-job medians was 11.44–13.24 ms for LoopRun on the Mac and 0.406–0.422 ms on Linux. A dedicated C executable prepared in advance still had a lower total on both million-step passes on both platforms. Compiling C from scratch took much longer. The full results show translation, compilation and the first execution separately.

For a new program, ask which work the caller has already paid for. A prebuilt C program has already paid for its translation, optimization and linking. A new script has none of those advantages. The two comparisons answer different questions about the first request.

## What was checked

We retained every timing, including the losses. There were 2,304 observations per system. All paired answers, work counts, schedules and C source digests agreed. The Debian guest ran on the same physical Apple Silicon Mac with different Python and C toolchains. A distribution build adds an input check for unusual control characters and reproduces the timed answers. The evidence covers these integer loops and these environments.

[Read the results and reproduce both comparisons](RESULTS.md).
