# How a native scanner indexed 2,003 pages in about four milliseconds

A documentation tool has 2,003 Markdown pages in memory. It needs the level and title of every heading, in order, before it can show a table of contents. How long does that first request take if the tool still has to import its scanner?

On one Apple Silicon Mac, a prebuilt C extension returned all 7,584 headings in a median **4.12 ms on CPython 3.13.18 and 4.17 ms on 3.15.3**. DL, the Python scanner chosen in the [earlier study](../headings/RESULTS.md), took 11.91 and 10.92 ms in this test. Reference, the original regular expression scanner, took 17.01 and 16.92 ms.

## What the caller gets

The [C code](fastheadings.c) accepts a tuple of plain Python strings. One call to `_fastheadings.batch(pages)` scans the lines and builds a tuple for every page. It searches the existing Unicode data directly, creates title strings only for accepted headings and keeps track of fenced code examples. Each new page starts outside a fence. The result preserves duplicates, empty titles and the two pages with no headings.

Reference and DL call a Python function per page. Native handles the whole batch in one C call. The [measurements](RESULTS.md) cover the combined change. They cannot separate savings from fewer Python calls and savings inside the scanner.

## How the three scanners compared

The pages came from one repository and had already served as the earlier confirmation set. That study charged for compiling Python source. Here, both Python scanners had cached bytecode and the extension was already built. The earlier DL medians were 12.88 and 11.89 ms. The table uses only the new first-use pairs.

| CPython | Native vs Reference | Native vs DL |
| --- | --- | --- |
| 3.13.18 | 4.10442x | 2.87869x |
| 3.15.3 | 4.11868x | 2.62551x |

The [plan](PLAN.md) required all four ratios to exceed one. For each control, we divided its time by Native's in the same round and took the median of six ratios. Every possible ordering of the three methods appeared once. Native won all six rounds against each control on both builds.

One 3.15 Reference run took 50.86 ms while Native took 4.42 ms. That pair gave 11.49893x. It stays in the results. The records do not explain the delay. Across these 12 pairs with DL, the smallest saving was 6.21 ms.

## Two pages only 68 bytes apart

Two designed pages each contain two headings. On the [inline code page](../heading-cases/cases/DA/case.json), DL checks repeated hashes and backticks that never start a heading or fence. Native won all 12 first-use comparisons against DL across both builds. On the [fence page](../heading-cases/cases/DF/case.json), an opener of 55 tildes is followed by runs of 54. DL can search directly for a full closing run. Native lost all 12. It also lost 10 of 12 rounds on a batch of 95 short examples.

With modules already imported, Native won all 12 rounds on the fence page. On the inline page, it took about 10 microseconds against DL's 1.39 and 1.08 ms. That gave 137.58x and 106.09x against DL, and 9.43x and 9.73x against Reference. Those are single scans of a deliberately difficult page after import. Charging import reduced the inline advantage over DL to 4.18x and 3.00x.

## Which cost matters?

Each observation used a fresh interpreter. First included module import through the complete result. Prepared moved import outside the clock without a warmup scan. Both excluded interpreter startup, data loading, result transport and validation. All 432 batches matched the independent answers. A separate [integration check](transfer.md) verified 4,224 ordered link results without timing the complete link checker.

The [local build](native-method.md) took 259.84 and 241.53 ms in one observation per version, outside both intervals. Building just to scan those 2,003 pages once would cost more than either Python scan. If you can ship a compatible binary, test your own mix of pages and include import whenever the caller pays for it.
