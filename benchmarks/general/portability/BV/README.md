# Exporting production status pages

A print queue receives a laid-out report as a single vertical strip. Each sheet is 792 points high. A row describes one full-width drawing band as `(top, height, role, order_number, finished, planned)`. The top is an absolute integer coordinate. Bands are in increasing top order and stay entirely on one sheet.

Each generated page starts with a heading (role 0), followed by one or more orders (role 1) and a totals band (role 2). Orders occupy 20, 32 or 44 points to allow for wrapped text. The layout starts a fresh page when the next order would extend below point 720. Headings and totals use order number zero. Totals sum only the orders on that page.

## Page requests

`project(row)` returns the one-based page number. For every requested page, `special(rows, requests)` returns its first zero-based row index or −1 if absent. Order and repeated requests are preserved. For example, a band starting at point 792 belongs to page 2.

The baseline uses binary search on the original tuples. A one-element tuple containing the page's start coordinate sorts before every longer tuple with that same top. The candidate must also start before the page ends, which excludes hits on a later page after a gap. This takes O(log n) comparisons per request for n bands and constant extra space beyond the answers. Unsorted drawing commands would require a different lookup.

The optional `export_pages` helper finds the next page boundary and returns each complete slice of bands, including the heading and totals. Missing sheets give empty tuples. This separate step copies one reference per exported band. The lookup job ends at the first indices. Pagination and rendering are outside the lookup.

## Generated jobs

- **Ordinary** prints a daily report of 520–660 orders in sequence. The queue requests the next page until it encounters a missing one.
- **Adverse** reprints selected pages of a revised report with 1,170–1,320 orders. A short, unordered list saved from a longer edition can include stale page numbers. The operator also requests the last and first pages for proofing.

Run `python3 -B check.py` from this directory with Python 3.10 or later. It checks both seeds against a linear search and reconstructs entire pages independently from their headings.
