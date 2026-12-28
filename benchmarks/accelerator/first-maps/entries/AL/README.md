# Matching museum exhibit images to catalogue entries

A museum display imports image keys from several catalogue exports. Each key combines a collection, accession lot, object number and view. The image index stores uppercase keys, while the exports vary in capitalization. For example, `ceramics.0001.0001.front` becomes `CERAMICS.0001.0001.FRONT`. Periods, digits and leading zeros are significant. The keys are printable ASCII and case has no meaning in this index.

The seed gives the lot number. Each group of four consecutive records gets a new object number and four distinct view names. Even at 8192 records, the final object number is only 2048. A change in letter case cannot erase the distinction between two records.

The single conversion uses the standard uppercase operation. The bulk implementation passes the same built-in string method directly to `map`, saving a Python function call per key. For batches of at least 128 keys it also checks for two forms of repetition.

* If the first two and last keys agree, a full count verifies whether one conversion can supply the entire tuple. Repeating a string reference is safe because strings are immutable.
* If the first 32 keys contain at most eight distinct strings, a local cache converts each distinct spelling once. The map still visits every position in order. The cache expires with the call.

The size and prefix thresholds are heuristics. A repeated prefix followed by distinct keys can add hashing and storage for almost the entire batch. A diverse prefix can hide later repeats. A single different key in an otherwise uniform batch can cost an extra scan. Even with reuse, uppercasing short ASCII keys can be cheaper than managing a cache. All paths allocate an ordered result tuple.
