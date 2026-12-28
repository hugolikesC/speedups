# Paper planning for revised catalogue proofs

A small print shop compares print runs while an operator corrects swatch catalogues. Each revision returns the edited proof ID, its new page count and an ordered tuple of plans for all requested runs. Duplicate tickets retain their positions.

## From byte edits to sheets

A page begins wherever the exact bytes `b"%%Page: "` occur at the start of a file or immediately after LF. The trailing space matters. Adding `# ` before a marker suppresses a page break. Removing a preceding LF can do the same even when the marker itself survives. This rule describes the shop's synthetic text export.

Each proof gets its own weighted `scan`. The state tracks the length of a marker prefix at the start of a line. Completing the prefix adds one page. After a mismatch or completion, the scanner ignores bytes until LF resets the state. Explicit edits let the scanner reuse unchanged regions when their incoming state matches a saved one.

The scanner's whole-proof count and any new shop settings go into a single `watch` update before planning the tickets. A colour correction can leave the count unchanged. A new page break can switch a one-page duplex job from single-sided stock to duplex stock. Only the selected spare allowance is read. A booklet exceeding the per-copy folding limit returns `("review", 0, 0)` before reading any allowance. A zero-page proof returns `("empty", 0, 0)` without reading shop settings.

An accepted plan gives the effective finish, total sheets and unused page slots. Single, duplex and folded booklet sheets hold one, two and four pages respectively. Round sheets up separately for each copy, then add the finish's spare sheets once per run. Unused slots exclude spares. Two copies of a five-page booklet with three spares need seven sheets and leave six unused slots if the folder accepts two sheets per copy.

## Inputs and checks

The payload is `((proofs, settings), frames)`. Proofs pair unique string IDs with bytes. IDs must be distinct from the setting names `fold_limit` (positive) and `single_spare`, `duplex_spare`, `booklet_spare` (nonnegative integers). Each frame is `(id, begin, end, replacement, changes, tickets)`. Replace the half-open range of byte offsets in that proof's latest version, then apply absolute setting pairs. Each ticket specifies a known proof ID, positive integer copies and a finish of `single`, `duplex` or `booklet`.

Both streams maintain eight proofs over 18 revisions. The local stream keeps one ticket panel and makes small corrections. Turnover replaces a full proof each time and refreshes the ticket panel and a setting. The direct implementation counts line markers with `bytes.count` and `startswith` on initial proofs and subsequently only on the edited proof. It recalculates all tickets. For small exports, full replacements or cheap ticket arithmetic, building and updating scan indexes and tracking field reads can cost more than that direct approach.

With Python 3.10 or later and the supplied `speedups` package importable, run `python3 -B check.py`. The checks compare both paths to an independent line parser and sheet calculation, including hand-calculated plans, split markers, an empty ticket batch and both streams in four engine configurations.
