# When keeping the previous answer pays

Across twelve revisions of a public repository, an editor asked for 388 article outlines. Only 45 requests needed a fresh evaluation. On Python 3.15, rebuilding every outline took 7.39 ms. The [packaged validator](../../../docs/validated.md) took 0.88 ms. A simpler loop over the same saved fields took 0.93 ms.

The first comparison suggests an eightfold speedup. The second one tells us how to get most of it. Keep the last answer for each request. Record which fields contributed to it, including missing fields. If those observations still hold, the answer remains valid. An application that can already do this has much less to gain from changing its validation loop.

The article menu chooses the first available file from a priority list. Adding a new article can change a menu even when the earlier article stays identical.

## Where the time went

The [source workload](../retest/N/README.md) also generated topic cards. These read more of the repository. On the same seed they went from 4.95 ms to 2.42 ms, with little difference between validators. Combining both tasks and both seeds gives 24.63 ms for direct execution, 6.71 ms for simple validation and 6.60 ms for the package.

The comparison starts from an empty result cache. It charges for copying the initial state, applying changes, computing answers, recording dependencies, checking old values and producing every output list. The repository history has already been converted into edits. These numbers describe work inside the application after those edits are available.

## How the check works

A request records field names and their values in a dictionary. The latest state is another dictionary. To check a saved answer, Python tests whether the first dictionary's items are a subset of the second's. The state gives a missing field the value None. A later insertion breaks the subset relation and forces the request to run again.

The second shortcut applies when the request list is unchanged. All its entries were valid at the previous yield. With a single edit, each entry can check just that field. Several positions can refer to one entry. When an evaluation follows a different branch it replaces the whole record of the fields it used, even if the answer stayed the same. A request returning after an absence gets a full check.

A [test suite](../../../tests/test_validated.py) exercises changes of branch, repeated requests, reusable frame buffers and two regressions from a different implementation. It also tests bytes, strings and integers under Python's strict comparison warnings. In that mode, the package checks types explicitly. The [V prototype](../retest/V/README.md) used a subset test even when that could raise an exception. All published times here use ordinary warning settings.

## Where it loses

On a build rules stream, repeated validation still had to run 5,860 of 8,371 requests. The package took 4.32 ms versus 2.66 ms for direct execution. On an allocation stream only 90 of 1,050 requests needed evaluation. Time fell from 2.47 ms to 0.35 ms.

Across the twelve initial streams and two seeds, direct execution won 14 times. Across the twelve retest streams and two seeds, it won 12 times. The validator had the better total time in each suite on Python 3.10, 3.13 and 3.15. The [paired measurements](RESULTS.md) show results for each stream. All workloads were known when we prepared the package.

## What to check before using it

Use a deterministic function that reads all varying inputs through the supplied reader. Give it every change in order. Keep the set of request IDs and field names small enough for the available memory. Each distinct ID retains one answer and its last set of observed values. Even deleted fields keep their names in the state.

Choose [TrackedMap](../../../docs/tracked.md) when entry limits or reader lifetime checks matter. If a request is nearly as cheap to execute as to look up, measure direct evaluation first.
