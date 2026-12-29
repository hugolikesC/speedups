# Verify cycles before caching a two-stage map

Each stage must use one exact key type from `int`, `str` and `bytes`. Callbacks must be pure, total and independent of identity. Inputs shorter than 16 use nested `map`.

At each stage a prefix and spaced samples screen for reuse. Only a full comparison authorizes repeating one block of answers, including a partial final block. Otherwise, enough sampled duplicates trigger ordered deduplication of raw inputs or a local `functools.cache` on finishing. Wrapping a private lambda keeps callback metadata untouched.

This can help when distinct records share expensive labels. Grouping 512 records by fours takes 128 finishing calls in `check.py`. Sampling can miss reuse, and materializing prepared keys takes linear space. If only the first three of 4,096 prepared keys match, the cache builds 4,094 entries to save two calls. A cheap finish makes that a poor trade.
