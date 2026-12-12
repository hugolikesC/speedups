# Can the next commit be a surprise?

A code browser can scan an entire branch in one go. An editor has a harder constraint. It must show the new list of functions before the next edit even exists. Can a worker take one commit at a time and still compete with the batch? We started the clock before launching it.

The [worker](../labs/history/live/README.md) reads a Git commit ID on standard input. It returns one line of JSON with every regular Python path and the list of functions and classes defined at the top level. Only then does the caller send another ID. Both live methods keep the Python interpreter and the previous revision’s file results. Each checks a new file once even if that file has several names.

## Make the comparison harder

Our [earlier results](release-windows.md) covered a caller that exited after every reply and saved its results to disk. Keeping Python open already removes many of those costs. We wanted to know how much more a caller could save by keeping Git open too.

The first live method asks Git for the full list of files on every request. It then launches a second Git process if it needs any file contents. The other method runs one Git process for the entire conversation. It reads the object describing the requested commit, then follows the directory IDs. A directory it recognizes from the previous snapshot already has a list of child objects. A directory absent from the previous snapshot must be read. The worker recomputes the object ID for every body it receives.

For outlines, the second live method won all 32 measured rounds. Relative to the first, it was 3.31× as fast on Requests, 2.54× on Flask, 1.76× on pytest and 1.45× here. Across the four histories, both methods checked 1,334 files to produce 19,238 path results. The new worker reduced 110 Git launches to four. It also won all 32 rounds for counts, by 3.07× to 4.95× on the project medians.

## What if the file has a new name?

Git gives identical contents the same ID. A rename can reuse a file result and a moved directory can reuse a whole subtree. The worker constructs the current path list, sorts by the original filename bytes and includes all copies in the answer. After each request it discards cached entries that no longer appear. Delete the last copy of a file and restore it two commits later, and the worker must check it again.

The benefit depends on the job. An outline here depends on just the file and the parser. If an imported definition can change the answer, the checker needs to track that dependency as well. A persistent worker also retains memory while it is idle. If you run only one check, the very first response may matter more than the total.

## Which costs remain?

On our repository, the first full outline scan took 887 ms against 811 ms for the other live method. The next 15 took just 118 ms in total against 651 ms. The full run came to 1,015 ms. A batch given all 16 IDs in advance won at 966 ms. On the other three projects the new live worker beat the batch on median time for outlines. It also beat the batch on counts for all four projects.

We used the [same four histories](../labs/history/live/PLAN.md) as before. The input sizes and earlier timings were known during development. One arm64 Mac ran CPython 3.13.18 and Git 2.56.0. The [results](../labs/history/live/RESULTS.md) divide medians of eight complete runs for each job and project. Each method went first twice. Startup, every reply and shutdown counted. There was no artificial wait between requests. The clock excluded fetching repositories, choosing commit IDs, verifying answers and writing the benchmark report.

Each run had to match the full output of a fresh scan at every revision. A separate listing of each tree checked the expected file and directory reads. The program also handled revisiting an old revision and repeating a request in tests. A passing test on local history cannot tell us the cost of a remote lookup or a radically different pattern of edits.
