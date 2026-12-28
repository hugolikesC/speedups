# Ink separation previews for a print layout

This application uses the `notify` operation from trial AB. An operator wants the objects that contribute ink to a selected page or press sheet. A proof returns all matching object IDs in the document's paint order. Sorting by object ID could change how overlapping artwork is drawn.

## Input and output

Each row stores a stable object ID and a bit mask. The six bits represent cyan, magenta, yellow, black, a spot ink and varnish, in that order from the least significant bit. A parallel label identifies the board holding each object. A card consists of several objects, including its photograph, description, price and accent. Some cards also have a varnish layer.

Each request applies its ordered board assignments before testing the chosen board and plate mask. An object appears once if any selected bit overlaps its ink mask. An empty proof is an empty tuple. Moving a card preserves its objects' relative paint order. Masks and row positions remain fixed. The result is an ordered tuple of all proofs. Rasterization and ink coverage calculations are outside the operation.

## Workloads

* **Ordinary** covers a catalog of 40 to 48 pages. The operator checks seven facing spreads. Each review shows both full pages, exchanges a card between them, then checks a selected color plate and black on each page.
* **Adverse** covers 8 to 12 crowded press sheets. The operator swaps strips of three to six cards across sheets before each preview. Three passes inspect all plates, process colors, then spot ink and varnish together. More objects move per edit and many belong to the same sheet.

The catalog has clustered page labels and related groups of objects that move together. A spread review has several queries without edits. The press job repeatedly changes dense groups. These patterns differ from individual subscribers entering and leaving scattered topic lists.

## Specialist and limits

`special` builds a byte array of board numbers inside each call. A native byte search finds successive positions of the requested board. The specialist checks the ink mask at each position and emits matching IDs in order. If an initial or newly assigned label falls outside 0 through 255, it uses a list of integer labels instead. An out-of-range query alone cannot match a packed board.

Setup and auxiliary space are linear in object count. Assignments normally change a single element. Conversion to a list costs one linear pass at most once per job. Each proof can scan the full label array and needs one mask test per member of the requested board. Repeated queries on small groups can justify retaining membership lists. No future request is inspected.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later. The checks compare both seeds and edge cases against an independent row scan, including repeated assignments, disappearing boards, wide labels, group growth, exact types and saved replies.
