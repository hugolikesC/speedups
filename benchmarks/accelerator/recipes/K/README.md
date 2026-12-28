# Page links for a print shop proof queue

A print shop keeps new artwork separate from the version approved for the press. The review board shows every open note on the latest proof. The press board shows only open production notes on the approved proof. A job awaiting approval gets a status card instead.

Each queue position returns its job ID, the complete displayed card and all page links in reading order. For example, the card below links to page 3 and the range from 5 through 6.

```text
v2 | 8 pages | Matt
• Check p. 3 and pp. 5–6.
```

A link is `(start, stop, first_page, last_page)`. The first two numbers give a zero-based, half-open character span in the displayed text. The second link above is `(37, 44, 5, 6)`. A single page has equal endpoints. The search recognizes standalone `p.` and `pp.` labels in either case, page numbers from 1 through 9999 without leading zeros, and optional ranges with a hyphen or en dash. Notes use valid ascending ranges.

## From edits to links

The payload pairs an initial field list with a tuple of frames. Each frame supplies absolute field edits and a queue of job IDs. The board selects either `review_JOB` or `press_JOB`, whose value is a version number or, for an unsigned job, `None`. A field such as `J001_v2` holds the page count, paper description and a tuple of notes. Each note contains a scope, a completion flag and free text. New proof fields and their selectors can arrive together.

The watched calculation follows the current selector to its proof. An inactive version can change without affecting the card. The first transformation filters notes and collapses whitespace. The second formats the header and bullets. A change confined to a hidden note can leave the formatter's input unchanged.

Search runs on those exact cards. Filtering and spacing change the highlight positions, so offsets from the original notes would be wrong. Identical cards can reuse matches, including empty results. Both implementations preserve repeated jobs, queue order and earlier replies.

## Checks and trade-offs

The local stream changes one or two jobs between refreshes and occasionally moves a priority job onto the board. The turnover stream replaces many proofs and changes the queue at each refresh. Both switch between review and press and produce 624 cards over 24 frames.

The direct implementation compiles the expression once per run and uses ordinary field lookups and `finditer` for each card. Dependency tracking, hashing the notes, retaining matches and converting hits to links all cost work. Frequent revisions or a cache smaller than the queue can leave little to reuse.

With the package on `PYTHONPATH`, run `python3 -B -S check.py`. The checks compare complete nested values and types in five configurations, including direct execution, verification, a three-entry cache and zero capacity.
