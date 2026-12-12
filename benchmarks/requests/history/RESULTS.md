# Reusing more than one prior path

The [analyzer](README.md) tracks three ways of answering the same questions. Direct shares work inside a single frame. Last checks one earlier path per question. History also checks older paths, sharing their common prefixes. They all produce the [original answers](../RESULTS.md). These are counts. They do not measure time or establish a lower bound.

## Executions and checks

| Stream | Direct | Last | History | Extra hits | Last probes | History probes |
|---|---:|---:|---:|---:|---:|---:|
| N/bottling-orders/613939 | 15,369 | 14,718 | 10,713 | 4,005 | 18,925 | 26,134 |
| N/kitchen-quotes/613939 | 33,379 | 1,621 | 1,565 | 56 | 94,001 | 94,133 |
| N/bottling-orders/928817 | 15,369 | 14,703 | 10,703 | 4,000 | 18,800 | 26,060 |
| N/kitchen-quotes/928817 | 33,048 | 1,592 | 1,531 | 61 | 93,065 | 93,233 |
| O/cafe-menu/613939 | 13,828 | 1,093 | 876 | 217 | 34,882 | 35,057 |
| O/rail-preview/613939 | 17,166 | 16,077 | 1,426 | 14,651 | 29,408 | 47,050 |
| O/cafe-menu/928817 | 13,857 | 1,045 | 819 | 226 | 34,722 | 34,907 |
| O/rail-preview/928817 | 17,094 | 15,907 | 1,407 | 14,500 | 29,305 | 46,859 |
| P/canvas-extent/613939 | 28,080 | 1,367 | 1,315 | 52 | 84,510 | 84,755 |
| P/inspector-reflow/613939 | 23,907 | 16,255 | 11,293 | 4,962 | 48,098 | 67,315 |
| P/canvas-extent/928817 | 28,080 | 1,372 | 1,327 | 45 | 87,603 | 87,854 |
| P/inspector-reflow/928817 | 23,905 | 17,193 | 11,895 | 5,298 | 48,213 | 68,805 |
| Q/airport-arrivals/613939 | 25,897 | 1,998 | 1,882 | 116 | 102,568 | 102,957 |
| Q/evening-deadlines/613939 | 28,393 | 21,204 | 21,001 | 203 | 67,380 | 76,799 |
| Q/airport-arrivals/928817 | 25,791 | 1,752 | 1,705 | 47 | 102,634 | 102,801 |
| Q/evening-deadlines/928817 | 28,352 | 21,277 | 21,081 | 196 | 66,420 | 74,722 |
| R/listing-import-checks/613939 | 43,146 | 40,081 | 30,279 | 9,802 | 51,828 | 57,335 |
| R/member-delivery-checks/613939 | 23,893 | 830 | 815 | 15 | 37,337 | 37,344 |
| R/listing-import-checks/928817 | 43,100 | 39,865 | 30,281 | 9,584 | 52,050 | 57,448 |
| R/member-delivery-checks/928817 | 24,878 | 839 | 835 | 4 | 39,262 | 39,267 |
| S/desk-assembly-quotes/613939 | 23,963 | 4,670 | 4,355 | 315 | 72,537 | 73,420 |
| S/garment-shift-plans/613939 | 20,322 | 20,153 | 20,123 | 30 | 28,838 | 34,071 |
| S/desk-assembly-quotes/928817 | 24,051 | 4,388 | 4,034 | 354 | 73,819 | 74,566 |
| S/garment-shift-plans/928817 | 20,213 | 20,045 | 19,992 | 53 | 28,543 | 33,987 |
| Total | 595,081 | 280,045 | 211,253 | 68,792 | 1,344,748 | 1,476,879 |

Probes count individual field reads and child checks during validation. A cheap calculation may cost less than its probes. A repeated encounter within one frame can use that frame's memo. Each full history stayed within the analyzer's two-million-reference and 64 MiB payload limits.

## Logical references

Last reports the largest count during each stream. History reports its final count with prefix sharing and the final count for separate traces. One reference means an observation or a terminal answer. Object sizes, tables and interning can change actual memory requirements.

| Stream | Last peak | History shared | History separate |
|---|---:|---:|---:|
| N/bottling-orders/613939 | 805 | 36,849 | 43,038 |
| N/kitchen-quotes/613939 | 2,075 | 5,101 | 6,528 |
| N/bottling-orders/928817 | 802 | 36,831 | 42,969 |
| N/kitchen-quotes/928817 | 2,104 | 5,066 | 6,406 |
| O/cafe-menu/613939 | 1,268 | 2,827 | 3,149 |
| O/rail-preview/613939 | 1,707 | 4,914 | 5,842 |
| O/cafe-menu/928817 | 1,272 | 2,657 | 2,913 |
| O/rail-preview/928817 | 1,701 | 4,863 | 5,766 |
| P/canvas-extent/613939 | 1,554 | 5,049 | 6,537 |
| P/inspector-reflow/613939 | 1,336 | 39,312 | 62,023 |
| P/canvas-extent/928817 | 1,596 | 5,106 | 6,591 |
| P/inspector-reflow/928817 | 1,345 | 40,754 | 64,972 |
| Q/airport-arrivals/613939 | 2,334 | 8,608 | 11,436 |
| Q/evening-deadlines/613939 | 4,833 | 182,814 | 214,958 |
| Q/airport-arrivals/928817 | 2,280 | 7,598 | 10,015 |
| Q/evening-deadlines/928817 | 4,957 | 183,615 | 214,793 |
| R/listing-import-checks/613939 | 1,619 | 72,840 | 80,330 |
| R/member-delivery-checks/613939 | 1,813 | 2,171 | 2,243 |
| R/listing-import-checks/928817 | 1,625 | 72,892 | 80,392 |
| R/member-delivery-checks/928817 | 1,842 | 2,259 | 2,354 |
| S/desk-assembly-quotes/613939 | 4,329 | 15,732 | 19,894 |
| S/garment-shift-plans/613939 | 1,780 | 85,626 | 99,454 |
| S/desk-assembly-quotes/928817 | 4,321 | 14,556 | 18,327 |
| S/garment-shift-plans/928817 | 1,770 | 84,628 | 98,477 |
