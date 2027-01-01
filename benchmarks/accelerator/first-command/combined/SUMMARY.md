# When two processes can run together

A ferry planner needs prices, head counts, route times, parking estimates and a projection of tomorrow's queues. Six small results may matter more than the speed of any one calculation. If all the inputs are ready, what is the fastest way to get the complete set back?

Packet 1.1 covers six operations. It can sum across linked tables, combine nested index ranges, advance a repeating schedule, follow weighted paths, price a conditional rule and total a charge rounded to whole units. The caller supplies one JSON request per line. The program keeps the answers until it has checked every request. A bad final line leaves standard output empty. The command requires no running server and remembers nothing between launches.

## A stronger comparison

An earlier test found a large saving from avoiding dozens of separate process launches. That is useful for a caller still starting one command for each job. It leaves a harder question for someone who has already grouped the work. Here we gave a split solution two files. The original Packet handled the four familiar operations in one. The combined program handled the other two in the second. We prepared both files in advance and excluded the time to put the separate outputs back in order.

In one comparison we started the second program as soon as the first exited. In another we let both run together, giving the split solution the opportunity to use more processors. A third control used three commands, including the dedicated batch mode for conditional rates. We also ran the installed Python package in a single new interpreter. Every comparison checked the exact answers, including the order and final newline.

## What happened at launch

On 24 synthetic applications with 32 requests including long formulas, one combined launch took 9.73 and 9.31 milliseconds across two passes. Two grouped commands in sequence took 18.76 and 18.35 milliseconds. Starting the two together brought their time down to 12.66 and 12.16 milliseconds. The combined command still won on all 24 applications in both passes. The ratios against concurrent execution were 1.30× and 1.31×.

The single Python process took 5.42 and 4.70 times as long as the combined native command. An existing Python program can call the library without launching an interpreter. That changes the comparison. These measurements apply to a caller starting a new process with a prepared file on one Apple Silicon Mac.

The gap against two concurrent launches narrowed with 128 requests. Their times were 1.24 and 1.19 times the combined time. One application finished faster with two processes on the first pass. With just one request from the original four operations, Packet 1.0 won 18 and 17 of 24 comparisons. A caller with a single urgent request should avoid waiting for a batch to fill.

In total the harness recorded 4,032 durations in five workload groups for 6,336 new processes and checked 171,648 printed answers. Each job used three shuffled blocks. We took its median time then summed the medians to compare each pair. The second pass reversed the order of the jobs and of the methods within each job.

## The cost inside the command

The selected reader checks the command and expression directly for common spellings. It validates the remaining data as one complete JSON value. Escaped names and other forms can still go through the ordinary reader. On 32 compact requests in memory, the standard field reader took about 3.10 times as long. On full batches of 128 including launch and exit, the two command builds finished within two percent of each other overall. The reader missed its separate target for an improvement at launch.

The practical saving came from getting several different jobs into the same process. The right unit of comparison is the time until the caller has all the answers it needs.

[Examples](RELEASE.md) · [Complete results](RESULTS.md) · [Field reader study](split/RESULTS.md) · [Plan](PLAN.md)
