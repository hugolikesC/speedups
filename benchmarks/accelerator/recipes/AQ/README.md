# Model railway timetable proof sheet

A club prints departure cards for its layout. Each card has fixed columns for the service code and departure time, then a shared strip for the station and platform. Before printing, the club proofs the k widest strips to check the fit. After every batch of edits it wants the slot number, width in dots and current card for each selection. Wider strips come first. The lower slot number wins a tie.

The setup supplies k and a nonempty tuple of cards in slot order. Each card holds a service code, four departure digits and a pair of uppercase ASCII station and platform labels. Both labels can include spaces and digits. In this lettering style a space, I or 1 advances two dots, M or W advances six, and other characters advance four. Three spaces separate the labels.

Slots stay fixed, numbered from zero. Each frame replaces any number of cards by slot, at most once per slot. An empty frame reads the current proof sheet. The selection size stays between one and the number of cards.

## How the stages interact

The map projects each card to its label pair. Equal pairs always have equal widths because the code and departure occupy separate columns. Initial widths seed the ranking. Each update maps the new cards in edit order and pairs each width with its original slot. Only changed widths need ranking replacements. Two trains using the same labels can occupy two proof positions.

The proof sheet always reads the latest cards, even after a time correction or a change to a different label of equal width. Reusing a previous proof sheet solely because its winning positions stayed the same would miss those edits.

## Costs

The local stream retimes a few services and occasionally revises a platform or station. The turnover stream reassigns a large part of the board each round. The ranking can reuse its leaders through sparse edits. Larger batches may force a new selection.

The ordinary Python version keeps a fresh label cache for each job and uses a stable sort of the slots when any width changes or the first sheet is due. Its cache grows with the distinct label pairs. Widths are cheap to measure, so forming batches, managing keys and maintaining the ranking can cost more than this simple approach.
