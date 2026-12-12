# What happens when two algorithms share the same request?

The timing policy won eight of 27 comparisons with ordinary code. It lost all 27 comparisons with the fastest individual method. A second run with different inputs and a different timing order produced the same eight wins. If you know which method works, use it directly. The interesting question is what to do when you cannot tell.

## A spectacular win with an even faster alternative

Consider a processing pipeline where every stage must write to one of two banks, opposite to each predecessor. Discovering a single contradiction ends the search. The ordinary program visits the graph one layer at a time. The two alternatives use a queue and a stack. One explores nearby branches before going deeper. The other can reach a distant contradiction early.

On [one graph](N/README.md), the ordinary method took 1,443.56 µs. Sharing time between the queue and the stack took 50.96 µs, a 28.33× improvement. The stack alone took 21.00 µs. It finished after four turns. The queue needed 378. Another graph favored the queue. On the valid graph, both had to finish the traversal. Direct execution took 1.53 ms and the time-sharing approach took 4.67 ms. These examples illustrate how much the location or absence of a decisive observation matters.

A [trip history](K/README.md) produced the largest loss. A local check on an ordered list can prove that a long stretch belongs to one trip. The direct method exploits this to switch between scanning and skipping. It took 97.54 µs. The individual scanners and searchers each took about 289 µs, and sharing time took 657.71 µs. Choosing the better of two global strategies cannot reproduce all the benefits of making decisions inside the algorithm.

## The complete comparison

Nine independent contributors supplied three requests each. Seven implementations ran on every input. Three were controls. The remaining four shared a single thread between two resumable methods, switching after a fixed number of steps or according to elapsed time. Each scheduling rule had an equal-weight variant and one giving the first method nine times as much weight. The [measurement plan](README.md) fixed equal-weight time sharing as the primary policy.

Each number below divides direct time by the policy's time. A ratio above one favors the policy. The median case gave 0.456× on the first run and 0.460× on the second. The geometric mean was 0.772× in both runs. Summing one median per request gave 10.956 ms direct against 17.971 ms scheduled, then 10.997 ms against 17.710 ms. Those sums describe one particular workload mix.

Equal step counts produced six wins in each run. Giving the first method nine steps for each step of the second produced just four. It also came closest to the direct total, at 12.331 ms and 12.115 ms. A policy can win more cases and cost more overall. None of the four policies beat the best individual method on any case in either run.

## What we checked

The [full tables](RESULTS.md) link every task and both sets of raw timings. Each case had two warmups and 14 timed rounds, with each implementation occupying every timing position twice. Both runs used CPython 3.15.3 on the same arm64 Mac. Generation of the common inputs was outside the clock. Starting the methods, scheduling, producing an answer and closing suspended methods were inside.

A separate [audit](AUDIT.md) verified 2,646 elapsed times and 1,512 charge bounds per run. The central 95% ranges from resampling rounds gave 0.764× to 0.775× and 0.766× to 0.780× for the geometric mean. These ranges concern timing variation on this collection. The nine families are generated examples on one host. Other workloads may behave differently.

The timing bound controls the shares of work already observed within a run. It excludes some scheduler costs and cannot bound the speed of running a method alone. Use the technique only after measuring how much an unlucky choice would cost and how often it happens.
