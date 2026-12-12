# Handbook localization

An editor compares six editions of a synthetic photo software handbook. Each of 60 lessons has eight short passages. The editor moves a three-lesson window forward during catalogue import and backward during editorial review. Each page combines previews and counts for all six editions with a detailed view of one edition. Some caption edits make the old translations stale. Four background saves submit changes without opening a page.

`workload.cases(seed)["handbook-localization"]` returns `initial, count, compute, frames`. Build `desk = special(initial, count, compute)` and call `desk.apply(edits, requests)` on each frame. The result is an ordered tuple including duplicate requests. Edits take effect before any answers, even on an empty page.

## Resolution rules

The locale order is French, Spanish, Portuguese, Canadian French, Mexican Spanish and Brazilian Portuguese. Each regional edition can borrow from its matching parent.

A replacement takes priority over an imported translation. Either must match the current English source exactly through its recorded source text. If neither is current, try the parent and then English. A missing English source makes the passage unavailable in every edition. An empty string or empty byte string deliberately suppresses the passage and stops fallback.

The raw answer preserves the selected type. For display, imported bytes decode as UTF-8 with replacement of invalid sequences. The requested edition's product name fills the first `{app}` token even when borrowing text. Previews join eight lines with line feeds and show `⟨missing⟩` for unavailable passages. Fallback counts include both parent and English use. Replacement counts include only the requested edition's own replacements.

## Addresses and bounds

The first six inputs and questions hold product names of up to 48 characters. Each passage then has 25 inputs and 25 questions. Its English source comes first. The next 24 inputs are six records of four fields each, in this order.

1. Source at import
2. Imported bytes
3. Source at replacement
4. Replacement text

All passage inputs may be `None`. Other than imported bytes, present passage fields are strings. Each has at most 192 bytes or characters, respectively. The four groups of six questions return the local choice, effective raw value, origin and rendered display. After those blocks, each lesson and locale has four consecutive questions for preview, fallback count, replacement count and missing count. A full preview fits in 1,887 characters.

## Specialist and checks

The specialist builds the current answer table at startup. A source edit affects all six locales, a parent edit also affects its regional child, and a regional edit stays local. Changes are grouped by passage and resolved parent first. A per-edition index retains current templates containing a product token so a name change can refresh borrowed passages too. Only affected lesson and locale summaries are rebuilt. The fixed layout makes ordered lookup cheap but pays for initial materialization and updates outside the visible window.

Run `python3 -B check.py` with Python 3.10 or later. For seeds 1 and 2 each stream contains 12,006 inputs, 13,446 distinct questions and 12,992 requests over 116 frames. A fresh recursive memo reaches 75,936 distinct frame and question pairs, with maximum depth six. Both streams reach every question.

Conditional selection leaves some fields unread. The recursive evaluator reads 8,047 distinct inputs for seed 1 and 8,194 for seed 2. Separate fixtures exercise all 12,006 inputs, equal-looking branch switches, explicit blanks, stale translations, hidden edits and maximum-length previews. These are coverage counts only.
