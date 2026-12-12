# Gallery translation board

Ten galleries are preparing audio guides. Each has four short messages and up to four target languages. A tour can add, drop or reprioritize a language. A changed visitor route invalidates translations of the directions, including in languages currently off the board. The text and the editing schedule are synthetic.

`workload.cases(seed)["gallery-translation-board"]` returns `initial, count, compute, frames`. Create `board = special(initial, count, compute)`. Each `board.apply(edits, requests)` commits the entire input patch and returns a tuple in request order, including duplicates. A page with no requests still commits its edits.

## Rules

The scope is an ordered subset of `de es fr ja`, separated by whitespace. An empty scope puts a gallery on hold. All input fields and answers are plain strings of at most 2,048 characters. Comparisons strip outer whitespace and preserve internal spacing and case.

A preview is available only for a nonempty source matching the source used by the translator. A missing or blank preview needs translation. A current preview needs review until its source and wording both match the approved pair. A language works through translations before reviews, choosing the first message at that stage. The gallery uses the same stage priority across its required languages, breaking ties by scope order. A translation task shows the source and a review task shows the draft.

## Layout

Each gallery owns 69 consecutive inputs. The scope and four English messages come first. Then come sixteen records, grouped by language in the fixed order above and by message within each language. Each record contains the source used, draft, approved source and approved draft.

Each gallery has 47 consecutive questions. These offsets are zero-based.

| Offsets | Answers |
| --- | --- |
| 0–3 | Trimmed source messages |
| 4–19 | Current previews, or the empty string |
| 20–35 | Translation, review or ready status for each message and language |
| 36–39 | Language stages, with `off` for unrequested languages |
| 40–43 | First actionable text for each language |
| 44–46 | Gallery stage, assigned language and task text |

Questions 470–473 list assigned gallery tags in gallery order for each language. Direct requests for individual previews and statuses work outside the active scope. Ready and held galleries have no assignment.

## Specialist and checks

The specialist builds a 474-entry answer list at construction. For each changed gallery a 16-bit mask marks the records to refresh. A source change marks its message in all four languages. A translation or approval change marks one record. A scope edit needs only the summaries. All replacements are in place before the marked records are read. This keeps hidden records current and makes edit order immaterial. Inboxes need rebuilding only when an assignment changes.

Ordered lookups use `itemgetter` for multi-question pages. This design pays for every affected record even on empty pages. It depends on the fixed layout and keeps no history of edits.

Run `python3 -B check.py` with Python 3.10 or later. A fresh recursive memo checks each page. A second instance receives reversed edits and queries every field after each patch. Additional checks cover all 65 ordered language subsets, late activation, reapproval after a source change and a restart from a populated board.

| Seed | Requests | Distinct reached frame and question pairs | Changed call sequences | Maximum depth |
| --- | ---: | ---: | ---: | ---: |
| 1 | 5,724 | 27,418 | 1,111 | 7 |
| 2 | 5,724 | 27,376 | 1,122 | 7 |

Each stream has 120 frames and 12 background saves without requests. Changed call sequences compare a question's ordered reads and child calls to its previous demanded evaluation. Extra checks of dormant questions are excluded from those counts. No timing is inferred.
