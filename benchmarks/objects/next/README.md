# UTF-8 writer experiments — source snapshot

The [resumed comparison](RESUMPTION.md) uses the [original design](PLAN.md), [frozen sources](sources.json) and [new driver](compare.py). All five methods passed [the shared checks](writers.py) on CPython 3.10, 3.13 and 3.15. The four document streams and length diagnostics were published during an earlier pause. Treat them as known examples. The new applications are separate.

The released [flat dictionary writer](../../../docs/fastobjects.md) still uses A. The [completed results](../RESULTS.md) and [fresh-process repeat](../repeat/RESULTS.md) belong to that earlier comparison.

## Preserved materials

- [Document exports](documents/README.md) use 49 pinned public Markdown files. The four generators cover entire pages, passages, individual lines and table rows. The [checker](documents/check.py) reconstructs the exports independently.
- [String length diagnostics](scale/scale.py) and their [checker](scale/check.py) vary field sizes, escape positions and text. These source files were captured during development.
- The [memory plan](space/PLAN.md) separates caller-owned strings, scratch capacity and returned data. The [partial driver](space/driver.py) ends after the collection function. It lacks a worker entry point, command-line interface and verifier. It cannot collect a full record as published.

These files are outside the installed package. No performance or allocation result is inferred from them.
