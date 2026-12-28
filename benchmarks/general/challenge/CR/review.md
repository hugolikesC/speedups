# Ordered byte gathering with sparse repairs

The regular layouts are a good fit for native strided copies. A specialized
caller can also reshape each source once and directly slice its rows. The
competitor does this for station streams and wrapped histories. For dense
glyph requests it gathers each tile column once, splits it into bitmaps and
selects them in the original order. In the supplied atlas that takes eight
strided copies for 56 requests, but materializes all 64 tiles. Extra copying
can outweigh the reduction in calls.

**The main weakness is treating regularity as all or nothing.** In each
mesh job, six changed triangles move just 12 records. The reviewed planner
falls back to a separate slice per position. The competitor predicts a
stride from the first two indices, checks bounds and compares the requested
indices with that progression. If at most one in 32 positions differs, it
gathers the progression and repairs exceptions from the original frame.
Reading the immutable source preserves swaps and repeated references.
The index check and patch descriptors are shared across frames.

This can transfer to interleaved logs, raster tiles and mostly ordered
record batches with local edits. Validation still costs a pass over
accepted indices. Patching also requires a writable buffer and a final
copy. A misleading initial stride or many deviations can defeat this
strategy. Dense irregular jobs instead unpack the available fields into a
table and select by index. Sparse irregular jobs use direct slices. The
one-in-32 cutoff is a heuristic. No elapsed-time comparison was made.

Run `python3 -B check.py /path/to/trial.py` with CPython 3.10 or later.
