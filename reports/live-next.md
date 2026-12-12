# A one-GiB job in a much smaller worker

Across eight requests, each replacing 32 four-MiB Python files, the original live tree reader peaked at 149.53 MiB of resident memory. Counting bytes, lines and tabs from a reusable buffer brought that to 20.73 MiB. That is an 86% reduction in the worker's peak on this machine. In the same comparison the median time fell from 2.33 to 2.19 seconds. Memory is the compelling reason to use this version. The chunk worker won seven of eight paired transfer rounds. That is eight repetitions of one workload on a single computer.

## What used to stay alive

The [previous reader](../labs/history/live/README.md) kept one Git process open, requested several objects together and checked their contents against their IDs. Its Python code also gathered as many as 32 whole file bodies before using them. That is a good deal of storage for three integers per file. The [first change](../labs/history/live/next/stream/README.md) kept the ordered requests but handed back a verified file as soon as it was ready. The caller finished the analysis and released that body before taking another.

A Python outline still needs a complete source file for parsing. For counts there is a stronger shortcut. Update the Git digest and the two character counts on the same pieces of input. A short final read must ignore stale bytes in the rest of the buffer. Add a line once at the end of a nonempty file if its last byte is not LF. Check the exact size, terminator and object ID before accepting the result. The [chunk reader](../labs/history/live/next/chunks/README.md) does this with a 64 KiB scratch area and reads tiny files directly.

## Two measurements of space

The [allocation traces](../labs/history/live/next/limits/RESULTS.md) put the old peak at 134,251,116 bytes and the chunk peak at 96,838. This diagnostic starts after imports and connection setup. It misses much of the process, including the interpreter. In separate fresh runs the operating system gave the more useful 149.53 and 20.73 MiB figures above. The Git child peaked around 13 MiB for both methods. These peaks can occur at different times. Adding them would not give a measured system peak. Each space result uses three runs outside the clock comparison.

## Where the winning streak ended

The persistent tree plan had beaten the simple in-memory worker in every measured round on the earlier projects and replacement histories. On the new transfer case it lost all eight rounds. The [first retest](../labs/history/live/next/RESULTS.md) took 2.03 seconds with a fresh listing per commit, 2.23 with the tree reader and 2.17 with one verified body at a time. The simple reader trusts the IDs Git reports. The tree reader recomputes each received object's ID. The extra work matters once every blob changes. Separate timing runs have their own baselines.

The next test handed directory comparisons to a second persistent Git process. It starts with an empty tree and compares each request with the last one answered. There is no need to ask for the next commit in advance. This [method](../labs/history/live/next/delta/README.md) trusts Git for directory changes. On a generated history with 4,114 changing directories per revision, line counts fell from 268.63 to 159.91 ms. On Requests they rose from 95.31 to 107.75 ms. The extra process can be a poor bargain on small projects.

## How to use this finding

Use [chunks for counts](../labs/history/live/next/README.md) when large blobs make memory tight. Try the single-body reader for outlines. Compare the change listing on your own repository before relying on it. All measurements here used one Mac, Python 3.13 and four familiar project windows plus three generated histories. Each timed session includes launch, one full reply per request and shutdown. The harness checked the actual bytes against full recomputation. A fixed input buffer leaves other storage proportional to the selected paths, retained results and directory metadata.
