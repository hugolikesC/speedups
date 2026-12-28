# Keeping saved table views aligned with column swaps

Target R supports editing chains of byte transformations. This application uses its `keys` operation for a table importer. An import macro exchanges pairs of columns. A saved view must continue to show the same fields when their positions change. Each preview contains every updated column reference in its original order, starting with the initial macro and continuing after each replacement.

The references are zero-based positions stored in one byte. View boundaries stay fixed, so a catalog can concatenate all its reference lists. For example, exchanging columns 0 and 1 and then 1 and 2 moves the references `(0, 1, 0, 2)` to `(2, 0, 2, 1)`. Replacing the first exchange with 0 and 2 changes the preview to `(1, 2, 1, 0)`.

## Two review patterns

The table has eight sections of eight fields. One holds common fields and seven hold groups of readings. Each view uses two shared identifiers, one other common field and three to eight readings from one section. A local seeded generator records a series of position swaps within each section. The reviewer revises one to four steps per nonempty section, sometimes revisiting a step.

* **Ordinary** refreshes 48 to 72 views as the reviewer moves through all sections. The same identifiers recur throughout the catalog. The reference stream is longer than the byte alphabet, unlike a single keyboard layout.
* **Adverse** opens just one of those views and applies only the corrections to its readings section to the same initial script. A preview has six to eleven references. Even a small preview pays for processing the initial script, with few edits to reuse that work.

## Specialist

Starting with an identity lookup, visit swaps in reverse order. Prepending an exchange to the suffix exchanges two entries of the suffix lookup. One translation of the original reference stream then gives the complete preview.

The implementation records the rule positions for each section in reverse order. While exchanges stay inside their original sections, an edit can only affect the section containing its endpoints. Reset those eight entries, replay that section’s rules and translate the source again. Reversed or identical pairs give the same transformation. The specialist processes edits in order and builds all state inside the call.

For arbitrary two-byte exchanges, a cross-section rule or a replacement moving to another section switches to replaying the entire script in reverse for every subsequent change. This preserves correctness for any valid `keys` payload. The specialist is limited to exchanges. It assumes at most 256 positional codes, fixed view lengths and no column insertion or deletion. Table parsing and drawing the views are outside the operation.

Run `python3 -B check.py path/to/trial.py` with a reviewed copy of the target module. The checks compare complete byte snapshots for seeds 1 and 2. They also move field identities through the swaps in forward order and verify that each output position still refers to its original field. Additional boundary cases follow individual references through each step.
