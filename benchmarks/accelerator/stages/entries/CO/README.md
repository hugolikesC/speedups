# Locate proof marks on folded document sections

A print shop receives a list of marks to review on a paper proof. Each
mark names a page in reading order. The reviewer needs the sheet, face
and panel where that page appears before folding.

A section consists of four double-sided sheets folded and nested to form
16 pages. Sheet 1 is outermost. Left and right refer to the face viewed
upright, with odd pages on the right. The outer sheet has pages 16 and 1
on the front and 2 and 15 on the back. Each successive face pairs the next
page from the beginning with the next page from the end.

## Example

The ASCII record `012304 M0000000001-0035` identifies mark 35 in job 1.
Its first four digits give section 0123 and the next two give page 04.
The numeric page key is 12304. On sheet 2, pages 14 and 3 share the front
and pages 4 and 13 share the back. The answer is `0123/2/back/left`.

The generator cycles through a window of pages starting at a job-specific
offset. Each mark has a distinct serial number. A window contains at most
8192 pages in a circular catalogue of 9999 sections of 16 pages each.
No page can occur twice within one window, including across the wrap.
Consequently the mark index modulo the window size selects the same
numeric page key whenever that job is generated.

## Reuse within a request

The direct conversion reads the numeric key, separates the section and
page, and counts faces from the nearer end of the section. Two consecutive
faces belong to one sheet. Page parity determines the panel.

The batch conversion groups the six-byte fields before parsing them.
Fixed-width decimal encoding makes equality of fields equivalent to
equality of numeric keys. Multiple marks on one page can share a complete
label. Even with one mark per page, the placement after the section number
depends only on the last two digits. The first encounter with each local
page computes that suffix. Later sections use their original four digits
and the saved suffix. A final lookup restores the original mark order.

Both tables start empty. In addition to the output, the batch stores a
field for each mark, a label per distinct key and at most 16 suffixes.
For short lists the slicing, allocation and lookups may outweigh the saved
work. Different section lengths, binding directions or noncanonical number
formats would require a different layout rule or grouping key.
