# Print sheet labels for document layout objects

A print inspector follows a flagged object from a document layout to its
physical location on a proof sheet. Each object has a decimal address with
seven digits for the job, three for the page and five for the object number.
Leading zeros disappear when the address is stored as an integer. The first
stage removes the object number and restores the ten-digit page key used in
the print manifest. The second reads that key and formats a location label.

Pages start at one. Each section has sixteen pages on four nested sheets,
numbered from the outside in. On the first sheet, the front shows pages 16
and 1 from left to right. The back shows 2 and 15. The next sheet shows
14 and 3 on the front and 4 and 13 on the back. Each sheet consumes two
pages from either end. This convention repeats independently in each section.
It supports complete sections up to page 992 in the three-digit page field.

For example, address 4201800007 identifies object 00007 on page 018 of job
0000042. Its manifest key is 0000042018. Page 18 occupies the second slot of
the next section, giving the label "Job 0000042, section 2, sheet 1, back left".

## Where work can be shared

Distinct layout objects on the same page share a manifest key. A single
label can serve all of them. The handwritten batch implementation keeps
the key as an integer and splits it with division on the first visit. This
skips writing and parsing a decimal string. It also shares formatted job
names across pages, page positions across jobs and sheet descriptions across
sections. Even a batch of distinct pages can reuse these parts. Entries
are created as needed and results are appended in input order.

The batch keeps one label per visited job and page pair, one title per job,
one position per page number and sixteen possible panel descriptions. All
lookups expire on return. Small requests and scattered jobs may pay more
for the extra lookups and allocations than they save in formatting. The
shortcut assumes the same folding convention for every job. A variable
layout would need its layout identifier in the position lookup.

## Synthetic addresses

The generator walks consecutive pages across 128-page publications from a
seed-dependent starting page, cycling through the requested page count.
The starting index is below 2 to the power 30. Adding at most 8191 still
keeps the job number within seven digits. Each position in the cycle names
a different job and page pair. The object number is the record index, so
even repeated visits to a page have distinct addresses. The batch routine
works with arbitrary order and mixtures of publications.
