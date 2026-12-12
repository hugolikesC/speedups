# Stress the live Git worker

The original live comparison favored the persistent Git object reader in all of its recorded rounds. Test that observation where directory discovery or blob transfer might dominate the useful work. Freeze the combined code and fixture generators before timing. Publish losses.

Use three eight-commit histories. One changes a record in a huge flat catalog. Another changes a dense hierarchy of tiny records. Both include a few relevant Python files. The third replaces 32 four-MiB Python files on every request. Compare the original memory and tree plans with a verified streaming reader and a worker combining streaming with cached JSON rows. Keep the same byte protocol, one commit at a time, full sorted results, first reply and exit. No lookahead. All plans must match an independent full-content reference for every revision.

Measure counts on all three histories and outlines on the two small-payload histories. For transfer to earlier projects, use both tasks on the same four 16-commit windows as the earlier live benchmark. Record eight measured rounds per case in two blocks of the four cyclic shifts of 0, 1, 3, 2. Use one untimed pass per method, CPython 3.13, a fixed hash seed and a single machine. The primary comparisons use the median of whole-session durations, including startup and shutdown. Report first response and per-round wins separately. Retain all raw durations. Measure peak traced Python allocation separately on the large transfer. It excludes Git's own allocations.

Any further changes after these measurements will be separate exploratory experiments. The new stress cases are chosen to expose weaknesses. Neither these cases nor the four repeated project windows are a random sample of repositories.
