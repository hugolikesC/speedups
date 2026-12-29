# When 4,224 links point to 1,633 pages

A documentation checker can do the same work many times on its first run. In this project, 18 links point to one four-heading page. Ten spell the destination `I/README.md`. Eight use `../I/README.md` from directories one level deeper. Resolve each link relative to its source and all 18 land on the same file. The checker owes its caller 18 answers. It can scan that page once.

The portable Speedups function cut median time by about **55%** on two Python versions. It beat direct scanning in all six rounds on each version. An ordinary dictionary did even better, and the fastest method took advantage of how the links were ordered.

## What repeated?

The [audit](AUDIT.md) covered 2,983 Markdown files in a fixed revision of this repository. Of 8,631 inline links matched by the parser, 4,326 qualified for local Markdown lookup. The study set aside 102 directory links without a tracked `README.md`. The directory itself may still be a valid destination.

That left 4,224 links from 553 source files. Each input was distinct because it included the source, the link's position in reading order and the written destination. Caching that entire input would find no repeats. The opportunity appears after resolving relative paths, removing fragments and expanding directory links. At that point, a dictionary keyed by page can avoid 2,591 scans.

Counting every occurrence, the pages total 27,667,939 UTF-8 bytes. Counting each path only once brings that down to 10,096,132 bytes. A link to a long page can cost more to repeat.

The **All** task kept every occurrence. Each table started empty. Each answer included the resolved path and the complete list of heading levels and titles, in order. Four target pages had no headings. They still needed an answer. The checker preserved duplicates and inline markup. Checking whether a fragment names a real heading was outside the task.

## How the methods compared

These are median milliseconds for the complete All task. Lower is faster.

| Method | CPython 3.13.18 | CPython 3.15.3 |
| --- | --- | --- |
| Direct scan per link | 35.56 | 35.02 |
| Portable `map_stages` | 16.10 | 15.71 |
| Bundled native version | 16.65 | 15.97 |
| `functools.cache` on the scan | 15.81 | 15.18 |
| One-pass dictionary | 15.44 | 15.24 |
| Specialized index | 13.64 | 13.44 |

Dividing the Direct median by the Portable median gives **2.20831x** and **2.22894x**, respectively. On each version, Portable lost five of six rounds to the dictionary and five of six to `functools.cache`. The specialized index won every round against Portable. It remembers literal destinations while reading one source, shares scans by resolved path and handles simple filenames directly.

The native medians hide two outliers. In the first All round, Bundled took **291.60 ms** on 3.13 and **275.21 ms** on 3.15. Both remain in the [measurements](RESULTS.md). The records do not establish why those calls took so long.

## When every page is different

The **Unique** task kept only the first link to each of the 1,633 targets. Direct took 13.58 and 13.38 ms. Portable took 14.00 and 13.73 ms, losing 11 of 12 rounds. Compare methods within each task because Unique also returns fewer answers. A fresh table has a cost even when it finds nothing to reuse.

## What the clock covered

Each of the 144 calls ran in a new interpreter on one Apple Silicon Mac. The documents, links and common scanner were ready in memory. The clock included importing Speedups 0.21.0 where used, creating lookup tables, resolving paths, scanning text and building every answer. It excluded interpreter startup, package preparation, file loading, link discovery and result checks. Every call matched an independent answer exactly.

The [plan](PLAN.md) fixes those boundaries. This is one repository on one machine. For a different collection, count how many links converge on the same page and compare the simple dictionary before choosing a more elaborate method.
