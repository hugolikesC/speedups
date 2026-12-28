# Expanding byte records with a lookup table and bounded page reuse

A decimal exporter reads three bytes with values 12, 0 and 255. It emits “12,0,255,” including the final comma. Each field depends only on its input byte. The exporter can format all 256 possible fields once, then look up the fields and join them in input order. If the next page repeats the first, it can return the previous output and skip every lookup and copy in that join.

The same pattern applies to mapping grayscale values to RGB triples and converting unsigned 8-bit audio samples to signed 16-bit PCM. Records can vary in length. The mapping must be pure, fixed and defined for all byte values. Each record must be a nonempty immutable byte string. Calls arrive sequentially as immutable pages of a fixed length of at least two bytes. Consumers must accept shared immutable results. A change to the mapping requires a new table and an empty cache. Stateful codecs and required per-item side effects rule out this shortcut.

## Deciding when to compare pages

Keep the preceding input and its result. Receiving the same object again always gives a hit. For distinct objects, a different last byte rules out reuse. If the last bytes match, check the entire page for equality before returning the saved result. An equal fresh page replaces the source reference. Every miss installs the new input and its joined output, even when the cache skips comparison.

Pages differing only near the end can make failed comparisons expensive. To limit that work, start a counter at zero. At the start of each call subtract one if the counter is positive. Choose a positive integer period q. When the counter exceeds q, skip comparison for distinct objects. Each failed full comparison adds q. An isolated failure from zero leaves the next call eligible to compare.

The counter never exceeds 2q. In L consecutive calls it can fall by at most L − 1 after the first decrement. Each failure adds q, so at most 2 + floor((L − 1) / q) full comparisons can fail, regardless of earlier traffic. Successful comparisons can still read both pages in full.

## What the checks showed

The demonstration in `experiment.py` compared complete results against direct rendering, table lookup alone and unrestricted reuse of adjacent equal pages. One stream switched between equal copies, unrelated pages, repeated references and nearly equal pages. For each conversion it contained 128 pages of 256 bytes. Direct rendering produced 32,768 individual records. Each table method required 256 records at setup.

With q set to eight, the bounded cache reused 23 results by identity and 39 by equality. It joined 66 pages and made 16,896 lookups against 128 joins and 32,768 lookups for the table alone. For RGB, the bounded method copied 50,688 bytes into joined outputs. The table alone copied 98,304. Allocator traffic was unmeasured. The cache made 171 reference stores, two per join and one per fresh equality hit. Each join can temporarily hold a reference per input byte.

Unrestricted reuse joined only 60 pages on that stream. In a harder case, changes coincided with eligible checks and repeats fell between them. The bounded cache joined all 128 pages while unrestricted reuse joined 18. Bypass the cache when every page is unique. For jobs under 256 bytes, building the table requires more conversions than rendering the input directly.

## Extending the table to fixed-width records

The programs in `trial.py` render indexed pixels through an RGB palette, escape binary data as octal text and calibrate instrument readings into signed little-endian samples. For equal record lengths, each byte position becomes a separate translation table. Translating the input once per column and interleaving the columns restores record order. This requires extra passes, temporary buffers and a final immutable copy. The adverse case encodes event counters as variable-length integers. Unequal widths trigger a fallback to gathering and joining records.
