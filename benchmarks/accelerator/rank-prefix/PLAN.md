# Can a short key prefix accelerate partial ranking?

The [previous attempt](../rank-width/RESULTS.md) lost time on many repeated text and byte keys. Fanout packs an order-preserving description of each label into a machine word. It distributes entries by the most significant differing range, visits only buckets needed for the answer, and compares the original keys when these words cannot settle their order. The candidate may still allocate two full arrays. There is no training, caching of results, pilot selection or cross-call state.

## Primary decision

Use 24 fresh synthetic applications and three input lengths of 1,024, 4,096 and 8,192. On each input, evaluate five intermediate limits of 65 rows, one eighth, one quarter, one half and three quarters of the list. That gives 360 equally weighted application, size and limit combinations per Python build. Each contributes the median of twelve complete calls to a sum for each method. Divide the smallest sum among the five fixed controls by the sum for Fanout. Require at least **1.10× on each build** for a positive decision. Keep both timings and losses even if it misses. The prefix of 16 and the full list are diagnostics, as are all splits by type, input size, limit or application.

The input generator was commissioned separately from the C implementation. It uses 24 new subjects, eight for each primary type. It includes exact tuple fields, computed keys, varied repetitions and order. The [generator](holdout.py) receives a fixed seed of 990601 plus three times the zero-based application position plus the size position. The last item in every row is an opaque identifier. All seven limits use the same rows at a given size. A size change also changes the seed. A post hoc comparison of two sizes cannot isolate the effect of input length.

## Controls and contract

Use Automatic, Columns, Getters and Sort from the [previous trial](../rank-width/PLAN.md) plus the original Width extension. The package controls come from the same 0.23.0 installations. The direct alternatives may use getters prepared outside the clock. Automatic makes its routing decision inside the clock. All methods return a tuple of original objects sorted by primary key, secondary key and input position. The final primary tie may extend past the limit. The entire group must compete. Source functions are pure, deterministic, total and may be skipped. A column has one exact type among integer, text and bytes.

Freeze all source hashes, binaries, inputs, full reference positions, schedule, decisions and table code before recording. Rebuild the ordered index using both keys and position. For both column projections and traced callbacks, rehearse exact output identity and the required multiset of evaluations of each key. Each large job also has 16-row and full-list checks. Keep timing separate from rehearsal.

## Measurement

Use a single Apple Silicon host and standard CPython 3.13.18 and 3.15.3. Visit a deterministic shuffle of limits at each size. For every job, shuffle the six methods and rotate both that order and its reverse through all positions. Each method occupies each position twice. The clock starts with rows, arguments and functions ready and ends after the complete return. Validate the identity of every result outside the clock before discarding it. Garbage collection remains on. Keep every positive timing from both builds. Stop on a wrong answer. Process startup, installation, compilation, import and row generation are outside this question.

These data do not predict performance on unsampled work or on a new process. A good result on a subset cannot reverse a miss of the combined target.
