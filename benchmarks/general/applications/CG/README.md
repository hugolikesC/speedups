# Catalog photo shortlist during metadata review

A catalog editor keeps a contact sheet of the 60 leading photos while reviewing product shots. The collection has fixed integer IDs in capture order. A metadata edit replaces the score for a photo. Each batch produces a complete ordered contact sheet, even when the editor just refreshes the view.

## Priority

The score is `12 * mark + 2 * stars + caption`. The mark is 1 for a pick, 0 for an unmarked photo and −1 for a reject. Stars range from 0 through 5. The caption bit is 1 when a caption is present. Thus picks precede unmarked photos, which precede rejects. Within a mark, more stars win, followed by caption presence and then smaller ID. A reject is demoted, never removed.

For example, an unmarked five-star photo with a caption scores 11. A new pick with no stars or caption scores 12 and moves ahead of it.

## Generated batches

`cases(seed)` creates 32 to 40 sets of 96 synthetic photos. The editor opens the sheet, then reviews one set at a time. Most edits move a rating by one star. Others set or clear a mark. After every four sets and at the end of a partial group, a captioning pass revisits picks and some unmarked photos. Every eight sets the editor refreshes without an edit. The payload contains only initial scores, sheet size and ordered batches of replacement pairs. No image files or captions are needed.

## Manual implementation

`special(initial, k)` builds a list of ascending IDs for each score. The first pass visits IDs in order, so each list starts sorted. On `apply(batch)`, binary search locates each moving photo in its old list and its insertion point in the new list. A batch affecting more than half the collection triggers a full rebuild in ID order.

The implementation sorts the occupied score keys in descending order when their membership changes. It takes IDs from successive lists until it has k. A saved tuple remains valid if every changed photo stays strictly below the previous cutoff score. A change at the cutoff triggers a fresh selection to resolve ties. Every instance owns its state and receives only the current batch.

The generated scale has 36 possible scores. The implementation also accepts arbitrary legal integer scores and sheet sizes. Setup and storage are linear in the photo count. A list insertion or deletion can shift an entire tied group. Sorting d distinct scores costs O(d log d), and rebuilding the reply copies k IDs. The grouping advantage can shrink when nearly every score differs.

Run `python3 -B check.py` here with Python 3.10 or later. It checks every reply against a stable full sort, interleaves independent instances and rechecks saved replies after both instances are gone.
