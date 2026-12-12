# UTF-8 writer experiments — source snapshot

**Status: paused before selection and transfer.** The [original plan](PLAN.md) compared [A](../A/README.md), [B](../B/README.md), [Reuse](../reuse/README.md), [Strings](../strings/README.md) and [Joint](../joint/README.md). No new winner was selected. The comparison driver and timing records for this follow-up were never produced. The input generators are published with the designs, so future experiments should treat these inputs as known.

The released [flat dictionary writer](../../../docs/fastobjects.md) still uses A. The [completed results](../RESULTS.md) and [fresh-process repeat](../repeat/RESULTS.md) belong to that earlier comparison.

## Preserved materials

- [Document exports](documents/README.md) use 49 pinned public Markdown files. The four generators cover entire pages, passages, individual lines and table rows. The [checker](documents/check.py) reconstructs the exports independently.
- [String length diagnostics](scale/scale.py) and their [checker](scale/check.py) vary field sizes, escape positions and text. These source files were captured during development.
- The [memory plan](space/PLAN.md) separates caller-owned strings, scratch capacity and returned data. The [partial driver](space/driver.py) ends after the collection function. It lacks a worker entry point, command-line interface and verifier. It cannot collect a full record as published.

These files are outside the installed package. No performance or allocation result is inferred from them.
