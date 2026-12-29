# Classifying text boxes by page band

A document importer separates running headers and footers from body text on eleven-inch pages. Each text box belongs to the band containing its top edge, even if it extends into the next band. The labels describe position only.

A record starts with exactly five zero-padded ASCII digits, then a space and a box identifier. The digits give the distance down from the top in hundredths of a point. At 72 points per inch, the page spans 79200 units. The first and last half inch are reserved for the header and footer. Coordinates 0 through 3599 belong to the header, 3600 through 75599 to the body and 75600 through 79199 to the footer.

For example, `03600 D8 P1 B4` places box 4 on page 1 of document 8 exactly at the start of the body. Other boxes aligned with it have distinct identifiers but the same prepared integer. A general pipeline could share the classification for that integer. The classification is only two comparisons at most, so maintaining a lookup can cost more than repeating it.

## First-batch implementation

Equal-width decimal fields sort in numeric order. The fast path compares each complete record to the bare strings `03600` and `75600`. A record exactly at a boundary begins with the boundary string and has a suffix, so it sorts after that string and enters the intended new band. The comparisons avoid slicing and parsing each coordinate. They preserve request order and require no assumptions about repetition.

This shortcut depends on the five-digit unsigned format and the fixed margins. Signs, variable field widths or leading spaces would require parsing or normalization. The list comprehension uses temporary space proportional to the batch before forming the result tuple. For tiny batches this allocation can outweigh the work saved.

## Synthetic layouts

Document, page and box numbers distinguish the records. The generator cycles through k heights by stepping 1201 units modulo 79200 from a seed-dependent start. The step and page height are coprime, so even 8192 successive positions have different heights. Repeating the first k positions reproduces each chosen height exactly regardless of batch length.
