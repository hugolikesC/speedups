# Prefix sharing under a stronger control

The transferable requirement is **prefix stability**. A preview, forecast or
clipped line must give the same first n values at every longer horizon. The
opportunity disappears when each source has just one requested length, even
if that request occurs many times. Exact request memoization already captures
all within-source reuse in that case.

The competitor indexes maxima directly by source ID. Small batches slice in
request order, accepting repeated copies of short tuples. When request count
times largest length exceeds 16,384, it uses a per-source table indexed by
length to share slices. The dense index also visits unused source slots, so a
large, sparsely queried catalog favors a dictionary.

Three application shortcuts challenge the shared-kernel comparison. For text,
only tab positions matter, so different labels can reuse the same layout.
Inventory can replay an entire week once its ending stock equals its starting
stock. The line kernel advances an integer numerator with a range and applies
floor division in bulk, preserving negative slopes and tie behavior. These
shortcuts depend on application semantics. They cost translation, checks or
tuple construction even when the reduction in interpreted work is small.

On seeds 1 and 2 the adverse jobs contain 298 and 309 requests but only
144 and 150 source-length pairs. Each source has one horizon. Tab layout
sharing constructs 607 of 1,021 and 527 of 1,065 column values after
normalization. The tradeoff reverses for repeated short slices. In the first
line job the competitor slices 3,083 positions versus 2,011 when slicing
each distinct shorter result once.

Run `python3 -B check.py /path/to/trial.py` for exact comparisons. The counts
describe generated values and shorter slice lengths. They exclude discovery,
tab normalization, cache maintenance and final collection. All of that work
is included in the entry points.
