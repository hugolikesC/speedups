# Target bytes for a shared link panel

Suppose every document displays the same site-wide panel of references, with one entry per directed link. An isolated checker opens each document once and downloads every panel target in full. How many target bytes does the check read without caching?

Each source folder contributes its direct document count from `folders` times the sum of target file sizes in bytes from `lengths`. Two links to the same destination cause two downloads per document. The estimate excludes headers and initial page loads. It models a shared panel because `lengths` lacks directory IDs for attributing individual links to their original folders.

The specialist sums document counts and target bytes separately, then multiplies. Distributivity preserves every pair, including duplicates. This takes two linear scans and constant auxiliary space.
