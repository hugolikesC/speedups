# Two exact reports after edits

`cases.py` exports `cases(seed)`. Each stream supplies a name, a pure report function, an initial dictionary and a list of frames. Apply a frame’s entire edit dictionary first, deleting keys whose new value is `None`. Then evaluate the requested IDs in order, retaining duplicates. Both streams use invented records generated with local `random.Random` instances.

## j-cartons

A shelf dashboard covers 120 items over four shifts, with 7,500 requests in 64 frames. Five pinned items also appear in the full list. Each handover records edits without refreshing the display. Busy scans touch 100 items and quieter scans touch 24. Stock includes local transfers. Outstanding inbound units are separate.

The report gives the minimum number of whole cartons needed to meet a target. Sufficient stock returns zero immediately. A shortage triggers a check for inbound units, then an item override or a shared group pack size. A purchasing hold returns `None` only if a purchase is needed. Individually cheap integer operations and frequent changes leave little time for bookkeeping.

## j-tray-yield

A test station releases results for one tray at a time. There are 864 requests across 48 frames and 18 trays. Each tray holds up to 24 parts. Each byte of the pending list names a supplier lot. A lot can occur repeatedly, and a shared calibration may change or briefly disappear. The report gives the chance of meeting the remaining quota, rounded down to parts per million. A met or impossible quota needs no rates. An unresolved quota with a missing rate returns `None`.

For `n` pending parts and a quota of `k` successes, retain failure counts through degree `n−k` in the product of factors `p + (1000−p)x`. Here `p` is the per-thousand pass rate. Evaluate at `B = 1024ⁿ` and mask away higher digits after each factor. Degrees only increase. All coefficients together weigh at most `1000ⁿ < B−1` for positive `n`, so no carries occur. Reducing modulo `B−1` adds the retained digits exactly since `B ≡ 1`. Divide their sum times one million by `1000ⁿ` using floor division. The model assumes independent tests even when parts share a rate. It does not account for correlated batch failures.

## Checks

Run `python3 -B check.py` with standard Python 3.10 or later. It replays three seeds against a direct search for feasible carton counts and an unpacked distribution of successful tests. It also enumerates tiny tray outcomes, checks read traces across edits and verifies deterministic generation. These synthetic streams exercise different update patterns and make no performance guarantee.
