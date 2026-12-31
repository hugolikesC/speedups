# One table query before the program exits

An order can match multiple offers. One way to price every compatible pair is to look at each order, visit each qualifying offer and add the corresponding price. If a million pairs match, that is a million contributions. But when only the total matters, an offer group can often supply its combined price to every matching order. [Speedups Sum](RELEASE.md) reads the question and its tables, finds those groups and prints one exact integer. The program exits after each answer. There is no saved table index.

For a range condition the program sorts distinct keys and computes running totals. A search then finds a threshold, and one subtraction can give the contribution of every key beyond it. Equal rows count separately, even if the keys match.

## A first run with a real clock

[Earlier measurements](../sum-query/RESULTS.md) showed the cost of launching Python and setting up a calculation. On a small job a faster calculation could still lose the race to finish. This time we measured from before the parent started a process until it collected the answer and the process exited. That includes file reading, formula parsing, checking the rows, building indexes and doing the arithmetic. All commands started with prepared files. Installation, compilation and creating the data were outside the clock. Files could still be in the operating system’s cache.

The [selection](SCREEN.md) compared 24 calculations on familiar jobs. Half the candidates could decline inputs that might exceed fixed-width arithmetic. Trying one of those methods before a complete solver failed to save the required 5% in total. We shipped [AM](engines/AM/README.md) alone. It uses machine integers where bounds permit them and arbitrary precision for larger values. We pinned the choice before opening 24 new applications, each with three sizes.

## What changed for the caller

Over 72 reserved jobs the sum of command medians fell from 3.70 seconds with the installed Python package to 0.79 seconds with Go. On the second pass those totals were 3.42 seconds and 0.88 seconds. The ratios were **4.69× and 3.90×**, with wins on every job both times. Even on the 24 smallest examples, the ratios against that package were 4.94× and 4.14×. A script written to run the original loops directly took 4.47× and 3.85× as long on the smallest jobs. On the largest jobs that gap grew to 34.59× and 24.35×.

A compiled rival changes the picture. It used the same reader and the second complete solver from development. It took 1.03× and 0.95× as long as the release across the 72 jobs. The release won 39 jobs on the first pass and 29 on the second. The substantial difference from Python includes runtime startup and implementation choices. These results give little reason to favor one of the two Go algorithms across all workloads.

## What a large ratio can hide

One familiar example combines four lists of 96 entries. The direct loop visits 84,934,656 combinations. Separating the contribution of each list cut 4.34 seconds to 13.09 milliseconds on the first pass and 3.88 seconds to 17.61 milliseconds on the second. The other general Go method finished sooner on the second pass. This example was part of development. It illustrates a favorable structure and carries no weight in the reserved total.

On 24 familiar questions about 3,439 public project documents, the general command also finished close to compiled implementations written for particular questions. All [4,280 launches](RESULTS.md) returned the expected integer. The two passes used one Apple Silicon Mac, the same Go binaries and two Python versions. Each job median used five interleaved launches. The second pass reversed both the job and method orders.

For a new workload, [try the examples](examples.py), then compare both commands on the same files. A question requiring the actual matching rows needs a different method. This one works because the answer can be much smaller than the set of matches.
