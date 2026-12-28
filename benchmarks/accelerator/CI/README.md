# Local file and symbol quick open

An editor offers eight destinations from a search across local projects. Some hits come from file names, others from definitions in a source index that can lag behind the files. The editor keeps the destination details separately and sends only match metadata to the ranking step. Two positions can have identical metadata and still refer to different destinations.

## Inputs and scoring

Each project root numbered 0 through 15 has a file revision and a symbol index revision. A negative revision indicates an unavailable source. The focus field selects the current project. Apply all revision and focus changes before ranking a frame.

Each candidate is a 20-bit integer. Bits 0 through 3 select the root. Bit 4 distinguishes a symbol hit from a file hit. Three five-bit counts starting at bits 5, 10 and 15 give the characters before the match, skipped inside it and after it. Each count is capped at 31.

A file hit starts at 200 points, with 20 extra in the focused project. A symbol hit starts the same way but loses 12 points plus three per revision of lag, capped at 20 revisions. An unavailable file source suppresses both kinds of hit. An unavailable symbol index suppresses only symbol hits. Suppressed hits score zero. Otherwise subtract three points per leading character, four per skipped character and one per trailing character.

Round to the nearest ten points, rounding halves up, then use the number of tens clamped to 0 through 20 as the ranking band. Return the first eight zero-based positions in descending band order, breaking ties by earlier position. Even suppressed hits remain eligible at band zero if needed.

## Session profiles

Ordinary sessions revisit a pinned result list from five roots. Each visit has six refreshes, including quiet redraws, edits and background index updates. Between visits the editor runs two or three new searches in other projects. Returning to the pinned search may bring a different focus or fresher definitions.

The adverse session searches all sixteen roots during a workspace rescan. Each of eight searches has five refinements. Every refinement produces a new candidate list while eight to twelve roots receive metadata updates. File sources can go offline and reopen with the symbol index still unavailable.

## Reusing work

For each of the 32 root and hit-kind combinations, the specialist computes one starting score. The character penalty depends only on the candidate. It ranges from 0 to 248, so a table made inside the call maps every possible difference to a band. Giving suppressed groups a starting score of zero works because subtracting any nonnegative penalty still gives band zero. Each candidate needs just one byte of band storage. Searching those bytes from the highest band down and from left to right within a band gives the specified tie order.

A job-local dictionary keys saved results by the complete ordered candidate tuple. When a list returns under changed starting scores, the specialist groups its positions by root and hit kind. It builds this grouping only on demand. From then on, changes to a group's starting score require updating just its members. The saved starting scores belong to that specific list, so a return after intervening searches accounts for every intervening update.

The ranking shortcut also applies when the scoring formula is unknown. Keep the last winner's old sort key, including position. If every changed position ranks strictly behind that key both before and after the update, every previous winner kept its band and no outsider entered. The whole ordered answer is still valid. Update the stored bands even on this path so a later drop can expose the correct replacements. A general runtime can apply this test to changed postprocessed values when the candidate positions are unchanged.

On each checked ordinary seed, 29 frames revisited an earlier list. The cutoff test certified 25 of those replies. Neither checked adverse stream revisited a list. New lists pay for scoring, lookup and storage. Comparing entire tuples still reads their contents, and many different lists increase memory use. The group offsets depend on this particular additive scoring rule.

The checker compares every frame with fresh scoring and full sorting. It also checks the input bounds, a hand-calculated tie and recovery sequence, changes while a list is absent, extreme revision gaps, short and long lists, and saved replies.
