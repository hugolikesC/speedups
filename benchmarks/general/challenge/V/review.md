# Challenging incremental state replay

The submitted method transfers to deterministic event processors whose
outputs expose all state needed by the next event. Its strongest weakness
is a correction that changes every later state. Even one changed byte can
require replaying the full history. A short edit alone gives no bound on
that propagation.

The competitor uses the same exact packed comparison and convergence
principle for inventory and cursor traces. It adds a job-local dictionary
of complete answers, table-driven transitions and a shortcut for stock.
After the last change, an old suffix entirely inside the capacity limits
certifies that no step clipped. A constant offset then remains valid if
every translated state stays in range. Byte translation marks violations
with 255, triggering ordinary replay.

This distinction matters for the adverse job. Only the first movement
varies, with nine possibilities across 40 snapshots. Every balance stays
between 4 and 20. At most nine snapshots require computation, and after
the first, each new suffix qualifies for translation. This exploits genuine
repetition and bounded additions. Distinct inputs that frequently hit a
limit can remove both advantages.

Light mode uses an independent full-scan alternative. Encode dim, neutral
and bright as base-256 digits 1, 254 and 255. Add one at every digit in a
single little-endian integer addition. Including incoming carry, dim yields
2 or 3, neutral yields 255 or 256, and bright yields 256 or 257. Thus the
outgoing carry is exactly the new mode, and only result bytes 0 and 1
indicate a carry. Two byte translations and integer conversion still
process the entire snapshot.

All setup and cache costs are inside each call. Dictionary storage grows
with distinct snapshots. The method is specialized to these transitions.
No timing conclusion follows from the work counts.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
