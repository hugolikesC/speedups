# When the faster algorithm depends on the input

A search can start at the wrong end. The last message in a machine log may carry the only error. A forward search then reads almost everything. Reversing the direction would solve that example quickly, yet it would also make the first error in a new log expensive. If the program has no idea where to start, it can give both methods a chance to finish.

The [scheduler](../speedups/race.py) takes several ways to compute the same answer. Each starts on demand. It works for a short interval, then either returns the answer or yields control. When the first answer arrives, the scheduler closes the unfinished tasks. A single thread can run the full experiment. The jobs need no previous queries, repeated inputs or saved answers. The caller does have to supply equivalent, resumable implementations.

## Eight independent cases

An independent contributor supplied three families of tasks with eight generated inputs. Every method received identical data. An ordinary implementation served as a strong reference. The test also ran each of the two resumable competitors alone. Every reported time includes the complete query from fresh task creation to the return of the answer. Setting up the graph, the sorted identifiers or the log happened before the timer.

On a two-megabyte log with a marker near the end, equal turns took 81.83 microseconds. Ordinary Python byte containment took 992.79 microseconds. Starting from the back alone took only 33.62 microseconds. This distinction matters. Giving both methods a turn recovered most of the benefit of knowing the right direction, with a cost for uncertainty.

Moving the marker near the start reversed the comparison. Ordinary containment took 34.88 microseconds. Equal turns needed 73.08. A missing marker was even more revealing. Each direction had to rule out nearly the full file. The combined search took 2.22 milliseconds, against 1.02 for ordinary containment. The scheduler knows that both methods answer the same question. It has no information about which parts of their internal work overlap.

A short shipment manifest raised another question. How many item numbers also appeared in a much larger sorted inventory? A set built for the query took about one millisecond. Giving a sorted merge and a binary probe equal turns brought that down to 157 microseconds. The probe alone needed only 56. On two similarly sized snapshots, building the set won. Across all eight cases, the equal schedule beat the ordinary controls twice. Better knowledge of the task can be more valuable than a general scheduler.

## What is guaranteed

Every advance of a generator counts as one step, including the one that returns its answer. With equal turns, two independent procedures finish in at most twice the steps of the better one. With nine turns for the first method and one for its competitor, the scheduler spends at most one extra advance per nine completed advances of the first method. The tradeoff is a longer wait when the second method is the better one.

This guarantee is about work counted at the boundary of each generator. One step can take an arbitrary amount of time. A slow database call, expensive initialization or a long cleanup can dominate the answer. A budget can cap the number of steps. It cannot interrupt a step that never yields.

[The verification program](../benchmarks/race/verify.py) compared measured work with an independent prediction on 20,000 schedules. It covered unequal weights, different block sizes, early completion and 7,925 interruptions. The check also confirmed that each started task closed exactly once.

The [complete comparison](../benchmarks/race/README.md) includes commands and raw samples for three Python versions. A good starting point is a workload where both methods win decisively on different inputs, each block returns promptly and either result is safe to use. Measure the losing cases before relying on a scheduler in a live application.