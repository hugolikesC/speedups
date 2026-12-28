# Indexing rows on the second visit during ordered searches

A configuration reader checks settings in priority order and stops at the first definition of a requested key. A missing key sends it through every row. Building a full index after that miss could waste memory if all later lookups end near the top. The reader can defer that decision until a second search actually reaches each row.

The same rule works when a text search needs the first three occurrences of a term or an invoice query needs every matching line item. Requests for different keys can share work because each direct search starts at the beginning of the same sequence.

## How the index grows

The selector in `experiment.py` starts with an empty dictionary and two lengths set to zero. H records how far any scan has reached. B counts the rows already indexed. The first B rows have been visited twice, the next H minus B rows once, and the rest remain untouched.

For each request, take matching rows from the indexed prefix in their original order. Stop if the quota is met or the whole table is indexed. Otherwise, resume at the first unindexed row. Up to H, append every visited row to the list for its key, including rows that fail the current filter. Beyond H, search directly without adding entries. Advance each boundary only as far as the search proceeds.

Suppose the rows in order are ink, pen and ink. Asking for the first ink visits one row. Asking for the first pen indexes that first ink and reads the pen. Asking for all ink now retrieves the first ink from the index, indexes the pen and finds the final ink by scanning. Both ink rows appear in order.

## What the rule guarantees

Define a request's depth as the number of rows a direct scan would inspect. A row enters the index on the second search whose depth includes it. All later searches can skip that row. Consequently, H and B are the largest and second-largest depths so far, counting ties and using zero for missing depths. The exact number of key evaluations is H plus B, at most twice the row count. The selector needs no forecast or per-row counters.

Use an immutable tuple of stable rows and a deterministic, side-effect-free key function defined on every row. Keys and search values are ordinary integers or strings. Process requests sequentially without reentry. Set a nonnegative integer limit k to return up to k matches in order. Zero gives an empty tuple. Omit the limit for all matches. Replies preserve duplicates and remain valid as the index grows. Rebuild after any change to the data or key rule.

## What the demonstration counted

On 2,048 configuration rows, one miss followed by 128 requests for early definitions took 6,208 key evaluations with direct scans, 2,112 with the adaptive index and 2,048 with an eager index. The adaptive method retained 64 row references in 64 groups and made 127 query probes. The eager method grouped all 2,048 rows.

For 128 searches seeking three occurrences each in a 2,048-token text, direct scans made 41,024 key evaluations, adaptive indexing made 767 and eager indexing made 2,048. All three returned the same 384 matches in order.

Each indexed row costs a dictionary access and a list append. Each distinct indexed key needs a group. Producing the output still costs work per returned reference. Two full misses followed by termination leave a complete unused index. Direct scanning fits a known one-off request. Repeated full scans favor eager grouping. Hash lookups can cost more than a short scan.

## A related test across applications

The variant in `trial.py` saves occurrence positions and a separate cursor for each requested label. It resumes searches for line breaks in a log, locates two sensor events to compute elapsed ticks and retrieves pages of waiting jobs by queue. Once cursor scans cover four column lengths, the next necessary extension builds a full position index. Exporting every queue once tests the cost of those initial searches followed by rebuilding.
