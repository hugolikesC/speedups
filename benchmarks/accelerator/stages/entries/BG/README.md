# Sortable page labels for a periodical index

A subject index has a separate link for every reference to a journal page. Several subjects can point to the same page. The index editor needs a display label at each original position so it can show links under their subjects or sort them into a reading list.

For example, a link record can contain

    note-2|The  Folded Sheet/2/4/9

The first stage drops the link identifier and keeps the entire page reference. The second stage produces

    FOLDED SHEET, THE  Vol 002 No 04 p. 0009

The title is filed in uppercase with single spaces. A leading A, An or The moves to the end if another word follows. The two spaces before Vol make a shorter title sort first when it is the beginning of a longer title. Volume, issue and page are zero-padded so that page 9 precedes page 10 in ordinary string order. The operation itself preserves the input order.

## Record assumptions

The identifier uses up to 30 letters, digits or hyphens. A vertical bar separates it from the reference. The title contains at least one word and uses up to 60 ASCII letters, digits and spaces. Three slashes delimit the positive decimal volume, issue and page fields with maximum widths of three, two and four digits respectively.

The synthetic catalogue has eight journals with four volumes each, four issues per volume and 64 pages per issue. An odd stride permutes the 8192 page positions. Each link uses its position modulo the requested number of distinct references to select a page from that permutation. Its identifier includes the batch and the original position, keeping the raw links distinct.

## First-batch implementation

The handwritten version keeps two dictionaries for the duration of one call. A repeated reference can reuse a complete label. For a new page, splitting at the last slash yields the issue reference and page number. The issue determines everything up to the page digits, so pages of the same issue can share a formatted heading even if all page references differ. Each input still contributes one output, including repeated links.

This approach retains one label per distinct page reference and one heading per distinct issue reference, plus the output. Different spellings or spacing can create separate entries with identical display text. With only a few links or one page from each of many issues, the extra splitting, hashing and storage may cost more than formatting each link directly.
