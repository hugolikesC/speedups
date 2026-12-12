# When every file changes

The [live Git reader](live.md) won 64 timed rounds against a Python worker that already reused file results. The measurements came from four histories where many files survived untouched. We wanted to know whether a program that saves process launches can still win if it spends most of its time reading new source.

## Test the same two programs

We ran the original Python workers on six [generated histories](../labs/history/live/churn/fixtures/README.md). Each starts with 32 files in eight folders. The next seven commits each replace one file or all 32. A file occupies 4 KiB, 128 KiB or 1 MiB, depending on the case. The two histories for each size share an identical first commit.

Every file contains an assignment, a function and a long comment. A replacement changes the function name and the number of blank lines. This lets us detect a stale answer in either of our two jobs. One reports the number of bytes, lines and tabs. The other parses Python and lists top-level definitions. The size of each answer stays fixed within a job and history, even when all the files change.

The two workers start Python once. Both check a file only if its content ID is absent from the previous snapshot. Both print the complete list of answers and wait for the next request. One starts Git twice for every commit, first for the paths and then for the new file contents. The other keeps one Git process alive and remembers directory objects between requests.

## Where the costs move

We [selected the largest replacement](../labs/history/live/churn/PLAN.md) as the main test before timing. For the count job, the caller asks for the same 32 paths eight times. Over all eight commits, each worker has to accept and scan 256 MiB of new content.

We expected this case to favor separate Git invocations. The persistent reader won all eight rounds. The median dropped from 725 ms to 606 ms, a gain of 1.20×. For outlines the advantage shrank to 1.12×, from 1,198 ms to 1,069 ms. File size made a large difference. When each file was 4 KiB and all 32 changed, the factors were 3.05× for counts and 2.91× for outlines.

## Change just one file

With one 1 MiB file changed at a time, the first reply still requires 32 MiB of source. All seven later replies together need only 7 MiB more. Each worker checks 39 files in total. That first request now accounts for 82% of the source bytes in the entire run.

For outlines, the first reply took 219 ms with the persistent reader and 209 ms with the other worker. The next seven replies went from 218 ms to 30 ms combined. Overall the persistent reader won by 1.68×. For counts it won by 2.01×. Across the six cases and two jobs the persistent reader won all 96 comparisons of complete runs. A caller that needed only the first answer could still lose.

## What can we infer?

The workers differ in several ways. The one-process Git reader recomputes object IDs as it goes. It can also hold 32 file bodies at a time before analyzing them, up to 32 MiB in this experiment. The other worker trusts the IDs Git returns and can start analyzing one file while Git prepares the next. The [results](../labs/history/live/churn/RESULTS.md) compare the full programs. Counting input bytes alone cannot isolate the cost of a hash or a process launch.

The experiment uses an intentionally repetitive comment, so Git can compress a large file into very few bytes. A megabyte of ordinary code with thousands of definitions could spend more time in the parser and produce a much larger response.

We timed startup, every reply and shutdown on one arm64 Mac with CPython 3.13.18 and Git 2.56.0. Each job got one warmup and eight measured rounds, reversing the order within pairs. The ratios divide median totals. We compared every output byte with a [separate reader](../labs/history/live/churn/expected/README.md) after timing. We could also derive all 96 expected answers directly from the file names and edit indices without invoking the parser.
