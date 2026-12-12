# Separate loader overhead from freshly staged library files

The earlier startup experiment wrote a new library for each native
process. This follow-up measures two separable choices on the same
synthetic basket. How much does the Python loader matter on a stable
file? How different is loading newly written copies of identical bytes?

## Fixed comparison

Use the [parent protocol](../PLAN.md) for the complete 2, 256 and 4,096
update streams, checked against its independent matrix oracle. Keep the
parent driver and worker unchanged. Require their frozen SHA-256 hashes
before each run. Stage the same worker in every trial, replacing only the
native loader block in memory to support three routes and an origin check.

Use the following order of method labels.

1. Plain Python, full direct calculation.
2. Checked Python NestedQueries.
3. Trusted Python NestedQueries.
4. Original fastqueries.load, fresh copy.
5. Original fastqueries.load, stable file.
6. Prebuilt load_queries, fresh copy.
7. Prebuilt load_queries, stable file.
8. Direct extension import, stable file.

For the last route inject the isolated one-file library directory into
the import path. The child receives neither the package nor either loader.
It therefore skips their public checks and is only a diagnostic control.
All five native routes use the same checked factory. Each requires the
loaded module filename to match the exact absolute path supplied.

## Files and clock

Read the single, previously compiled library once. Stage one private file
before any warm round and keep it fixed across every length and loader.
Every copy arm writes the same bytes to a fresh private folder before its
clock starts. Use equal-length directory names. Keep all 55 artifact
files until the end, then verify every byte against the original and
require distinct filesystem identities. These are ordinary writes,
without hard links. Never time compilation or staging.

Start a fresh interpreter per trial in a new minimal checkout containing
the worker and just the selected helper and package initializer, if any.
Use -I -B -S. Start the parent clock immediately before subprocess.run
and stop immediately on its return after output capture and child exit.
Include imports, loading, workload preparation, all updates, formatting,
writes and shutdown. Require success, empty stderr and all expected
output bytes, including warmups. Verify outside the clock. Keep the raw
method order, artifact tokens, nanoseconds, byte counts and SHA-256 values.

For each length in ascending order, rotate the eight labels left by the
zero-based length index. Run one excluded warm round in that order.
Then shift the indices (0,1,7,2,6,3,5,4) cyclically by 0 through 7
modulo eight. Every method appears once in every position. Every ordered
pair of different adjacent methods appears once. This gives 216 launches
per interpreter, including 24 excluded warmups. Run CPython 3.13 and
3.15 separately. Do not remove outliers, retune or combine lengths.

Report all medians. The primary comparison at each length is the stable
original median divided by the stable prebuilt median. Also give copy
over stable for each helper, stable prebuilt over direct, and checked
Python over stable prebuilt. File caches may be warm, and a fresh write
can warm them too. This design compares fresh file identities to a reused
one. It cannot separate operating-system cache, loader and filesystem
mechanisms or predict a different host.
