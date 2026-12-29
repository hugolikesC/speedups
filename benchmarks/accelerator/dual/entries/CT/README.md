# Ordered reuse at two stages

A label printer fits eight labels on a sheet. Preparation rounds each request up to a sheet count, then the final step produces a tray code. Requests for 1, 8, 17 and 9 labels yield S01, S01, S03 and S02. The first two requests can share a code even though their inputs differ.

The mapper processes blocks of at most 4,096 items. Each block starts with fresh lookups. A small sample of raw positions can suggest repeats. Before grouping, the mapper checks that every input in the block has the same eligible type. An insertion-ordered dictionary supplies distinct keys in first-use order. Grouping proceeds only if it removes at least an eighth of the requests. The same dictionary then maps each position back to its answer. A single distinct input needs only tuple repetition.

Preparation runs lazily. A short prefix of actual requests records the first output position for each value of the first eligible intermediate type. A hit copies an already resolved answer. If fewer than one in sixteen prefix requests hit, nested built-in maps process the rest directly. A constant prefix uses a guarded equality check until the first change, then ordinary dictionary lookups resume. Short work lists use the direct path throughout.

Only exact integers, strings and bytes enter lookups. Other intermediate types pass directly to the final function. Separate type checks keep booleans, subclasses and mixed text and bytes out of the same lookup. Position zero is a valid hit, and final values need no comparisons or truth tests. Each answer is resolved before the next preparation. Callback errors propagate. An unexpected end of a map signals a callback StopIteration and raises RuntimeError.

Each stage holds at most one block of keys. A sample can miss widely spaced repeats or exaggerate a brief run. Repeats across blocks may be recomputed. For cheap functions, checking types, building lookups or copying answers may cost more than the saved calls.
