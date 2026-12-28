# Reusing contiguous runs of exported rows

For append-only or scrolling exports, a batch can represent each snapshot
as a pair of indices into a growing sequence of rows. This competitor
decodes the sequence once per uninterrupted run and slices the resulting
tuple for each requested view. A short byte probe only nominates a slide.
Reuse requires an LF boundary and an exact comparison of the entire shared
suffix. A broken run starts a fresh split and activates an exact row
dictionary for the remaining runs. All storage belongs to one job.

The approach transfers to independent, immutable record transformations
where the complete snapshot batch is available. It avoids an intermediate
tuple of surviving rows on a slide. The initial run also avoids per-record
cache operations, at the cost of decoding duplicates within that run.

Across seeds 1 and 2, the growing exports sent 400 rows to the mapper for
8,226 output records. Scrolling geometry sent 402 for 5,902. The corrected
feeds sent 763 for 8,208. Shuffles sent all 6,336 rows. These counts include
dictionary hits and exclude verification and output copying.

**The main risk is loss of contiguous overlap.** Shuffles preserve nearly
every record but force fresh splits, hashing and lookups. A direct row
dictionary can then do the same useful work without probing for slides.
Even successful reuse still requires byte verification and copying output
references. A long run also holds the raw rows and its decoded tuple until
slicing finishes. These tradeoffs depend on record size and ordering.

Run `python3 -B check.py /path/to/trial.py` to compare complete replies,
exact types, reconstructed input intervals and retained results.
