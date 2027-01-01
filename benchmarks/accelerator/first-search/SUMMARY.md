# What if we search for every word at once?

Most searches ask for one phrase. Reviewing a folder for a whole list of terms changes the problem. A loop that asks about each word separately can read the same file hundreds of times. [Speedfind](command/stream/RELEASE.md) takes all the terms together and reports which ones occur in each file. It starts from the files every time. A second copy of a term keeps its own line number and a second occurrence in the same file costs no extra output.

## From memory to a command

We tried 24 matchers on 72 generated jobs. The [first comparison](RESULTS.md) also had two ordinary Go searches. One loops over terms first and the other over files. We gave the baseline the better result for each job. Then we kept the chosen matcher fixed and used 243 files from this project. One word and eight words gave no gain. At 64 terms the repeated searches took 20.39× and 21.65× as long. With 1,024 terms they took 85.37× and 87.78× as long. That last group used a single term list on four collections.

Those figures start with every byte in memory. We then [launched six programs](command/RESULTS.md) to open files, search and print JSON. On the same four large requests, the faster repeated search took 7.17× to 9.74× as long as the original Speedfind. An alternative that already handles many patterns together made the comparison much closer. No group cleared a 10% gain in both passes against the quickest competing multi-pattern program for each job.

## Choose once, write a little at a time

A [second set of matchers](further/RESULTS.md) showed why the term list matters. Common prefixes can share work in a tree. For other lists it pays to look for a few bytes that quickly rule out most positions. The [new choice](choice/RESULTS.md) looks at up to 64 terms, including their lengths and whether their final pairs repeat. It can use three different matchers. On 96 new generated jobs in memory the original took about 1.50× as long. The best single fixed method came within 6% of the new total in both passes.

Finding the answer leaves another cost. The search represents each possible hit with a bit. Turning those bits into lists of integers, then into a second complete copy as JSON, can take far more space than the answer inside the search. The [direct encoder](output/RESULTS.md) visits set bits and writes the corresponding digits. Across 100 project jobs the original conversion took 6.39× to 6.50× as long. Compared with a simpler direct writer, the total saving was under a tenth of a millisecond per pass.

## What shipped

[Version 1.1](https://github.com/hugolikesC/speedups/releases/tag/speedfind-v1.1.0) checks the result before writing it in chunks. The [launch and memory study](command/stream/RESULTS.md) includes a build that changes only the writer. It accounts for most of the memory reduction. We repeated a one-byte file 2,048 times and supplied 4,096 copies of its sole byte as queries. That forced 8,388,608 numbers into the output. Peak memory fell from about 269 MiB to 6.4 MiB. Launch through exit fell from 276 to 132 ms and from 273 to 146 ms. With no matches, time barely changed.

Both passes used the same programs and reversed their order. For each input we took the median launch time for each program, then divided the sums of those medians. We checked every output byte against a separate Python search after stopping the clock. The archive includes the executable, Go source, tests and small sample files so you can repeat the check locally.

On 24 generated folder searches with 1,024 terms, version 1.0 took 1.20× and 1.25× as long as 1.1. Across the 100 project requests the total time changed by less than 2%. The 11,760 launches included some individual losses. Timings came from one Apple Silicon Mac and the operating system could retain file pages. Try a normal request and the largest output you expect. Saving memory on a dense report and finishing a typical search sooner are separate reasons to switch.
