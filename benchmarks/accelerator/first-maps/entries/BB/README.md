# Counting extra pages for a library reading packet

A library prepares a packet for a reading list from a 768-page anthology. A starter packet already includes some pages. The result is the number of additional distinct pages to print, even if several readings overlap.

Each input is printable ASCII bytes. A semicolon separates the assigned pages from the starter pages. Either side can be empty. Otherwise it contains comma-separated decimal page numbers or inclusive ranges in ascending endpoint order, with no spaces. Entries can appear in any order. Page numbers run from 1 through 768. For example, `1-9,7-14,20;3-4,14,99` requests 15 distinct pages. The starter supplies three of them, leaving 12.

## Synthetic lists

The book has 64 sections of 12 pages each. A plan chooses two sections and one of two opening excerpt lengths. The first two assigned range starts and the first starter range length recover those choices. An odd stride modulo 8192 visits all 64 times 64 times 2 choices before repeating. The seed also selects offsets for cross-readings and reference pages. The longest generated record fits in 55 bytes.

## Conversion and sharing

The single-item calculation represents page p by bit p minus one. It combines each side with bitwise OR, removes the starter pages and counts the remaining bits. The page limit keeps the integers small.

The batch implementation first groups equal records. It also shares whole page lists across either side of different records, then shares individual spans when the lists differ. A span from a through b has mask `(1 << b) - (1 << (a - 1))`. This sets exactly the requested consecutive bits. Using complete byte strings as keys preserves the meaning of each fragment. The final lookup restores every input position, including duplicates.

All dictionaries are local to one call. Their size grows with the number of distinct records, lists and spans. Tiny batches or lists with little common material can spend more work on dictionaries than on parsing. No particular section order or pattern of reuse is required for correctness.
