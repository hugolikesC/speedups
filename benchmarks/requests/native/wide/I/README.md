# A translated print manual

Run `python3 -B -bb check.py` with Python 3.10 or newer. The two synthetic
streams use only the standard library. This is a correctness fixture with a
specialized alternative. It contains no timing results.

`cases(seed)["print-manual"]` describes 64 print presets for eight reports in
eight paper sizes. Each has an English, French, Spanish and German Markdown
page. One review builds eight pages, their index titles, a comparison of
paper settings and all 16 rows for the copy editor's selected proof. Four
passes in seeded chapter order give 128 frames and 5,120 requests.

Local reviewers revise proof notes while unrelated translations arrive.
Occasional edits change a shared label, a numeric default in all languages,
or the switch that includes a second table of layout settings. A translated
string set to `None` follows its English source. An empty string deliberately
suppresses the text. The English copy is always present.

## Layout

The first 8,520 of 9,608 inputs are four parallel catalogs of 2,130 text slots.
Each starts with 16 labels and two table headings, followed by 64 blocks of
a title and 16 pairs of limit and proof text. Next come 1,024 integer defaults
in millimetres, then 64 switches valued 0 or 1. Strings are ready for insertion
in Markdown. The fixture does no escaping or translation itself.

| Question IDs | Returned string |
| --- | --- |
| 0–8519 | Resolved catalog entry |
| 8520–12615 | Setting row |
| 12616–13127 | Eight-row table with heading |
| 13128–13383 | Complete page with one or two tables |

The eight pages can reach at most 434 questions in their own language per
frame. Only proof notes and the second table's limits can require English
fallback in the generated stream. That adds at most 192 questions in each
of 96 translated frames, for an overall bound of 73,984 question-frame pairs.

## Specialist

`special(initial, count, compute)` returns a builder whose `apply(edits, requests)`
accepts an input replacement dictionary and a tuple of question IDs. It returns
an ordered tuple after all replacements, even for an empty request.

The builder copies the inputs and resolves all text at startup. It records
whether a translation inherits English or supplies its own text on every edit,
even if the visible text stays equal. English edits flow only to entries still
inheriting English. A changed cell clears its row and table, and clears the
page if that table is visible. Switching visibility always clears the page.
Shared labels clear a strided slice of rows, the corresponding tables and all
pages in that language. No dependency lists or old versions are needed.

Each cache miss for a row or table fills the missing siblings in that table.
An isolated row can therefore cost up to eight row renders. Setting up the
catalog and retaining composed strings also have costs. This specialist
requires the fixed schema and cannot evaluate arbitrary callbacks.

The check uses a fresh recursive memo each frame, verifies the five-call
maximum depth and visits every question separately in reverse order after
extra edits. Controls include delayed requests, duplicate IDs, two independent
instances and inheritance changes that leave visible text unchanged.
