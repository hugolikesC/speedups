# Does the Git shortcut work on other projects?

On this repository, saving Python outlines between launches cut the time for 16 commits from 13.58 seconds to 2.69 seconds. That [5.06× result](restarts.md) came from a growing codebase where most of the old files stayed unchanged. We took the same tool to three other projects and asked the same question. Would it still pay to save one generation of results if Python exited every time?

We [picked release tags](../labs/history/restart/transfer/PLAN.md) for Requests, Flask and pytest. For each one we used the release commit and its 15 immediate first-parent predecessors. The scanner returned an outline of every regular Python file at every commit. It never imported or ran those programs. These are timings for inspecting source code. They tell us nothing about the speed of a web request or a test run.

## Three sizes of improvement

| Project | Fresh scans | Keep the previous results | Speedup |
|---|---:|---:|---:|
| Requests | 2.134 s | 1.649 s | 1.29× |
| Flask | 2.393 s | 1.580 s | 1.51× |
| pytest | 5.351 s | 1.994 s | 2.68× |

The returning worker won all six rounds for the outline task in every project. On the first revision of each project it had a higher median time. The first run has to do all the parsing and also write a file. The rest of the sequence can make up the difference.

Even the fresh scanner shared identical files within a commit. For pytest it saw 4,096 file appearances but needed only 3,888 parses. The returning worker reduced that to 293. Git’s transfer of file contents fell from 48.58 MB to 5.02 MB. The worker still had to launch, ask for every path, read and replace the saved file, then print every answer. That final output alone was 1.88 MB across the 16 commits.

## What if almost no computation is needed?

Counting bytes, lines and tabs made the same savings in input traffic. The median gains were just 1.019× for Requests, 1.070× for Flask and 1.086× for pytest. The Requests count lost one of six rounds. These numbers are sensitive to small changes in overhead.

The [breakdown](../labs/history/restart/transfer/RESULTS.md) separates commits where any Python content changed. On the twelve later Requests commits with changes, the count took 1,187 ms with saved results against 1,173 ms fresh. The three unchanged commits went from 296 ms to 241 ms. If every needed answer is in the saved file, the worker can skip launching a second Git process. This breakdown was added after we counted the edits.

Why can Git skip reading the bytes? The scanner remembers each answer by the ID of the stored file. A different name for the same bytes can share the result. A checker that reads other files would also need to know whether those files had changed.

## Can a second machine use the file?

On Requests the saved outlines bought about 486 ms over 15 handoffs. Divide that by 15 to get 32.4 ms. A constant extra delay of that size per handoff would erase the median advantage. The same calculation gives 54.2 ms for Flask and 223.8 ms for pytest. For the Requests count it gives only 1.9 ms. These are thresholds calculated from local results. The experiment included local reads and writes but never transferred a file over the network.

If every revision is already available, one Python invocation with three Git processes did better. Outlines took 191 ms, 216 ms and 506 ms respectively. That option needs advance knowledge of all the commits.

The [measurement guide](../labs/history/restart/transfer/README.md) links source digests, work counts and raw trials. The comparison includes Python startup, Git operations inside each scan and the entire JSON output through process exit. Times are medians of six rounds on one arm64 Mac running CPython 3.13.18. Each method went first twice. We compared the bytes with fresh recomputation and reconstructed the output digests with a separate Git reader. Three short release histories cannot predict the size of a gain in a different project.
