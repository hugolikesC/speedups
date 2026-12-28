# Sorting an urban photo collection after edits

A catalogue prepares a colour collection of buildings, bridges and skylines at dusk or night. The contact sheet needs one sort key for every thumbnail in its original position. Zero hides an image. Visible images can be sorted by decreasing key, keeping the original order within a band. Two photos with identical metadata still occupy separate positions.

## Metadata and scoring

The synthetic catalogue supplies one 16-bit metadata word per thumbnail. Only the low 16 bits are significant.

| Bits, counting from zero | Meaning |
| --- | --- |
| 0–2 | Architecture, bridge and skyline tags |
| 3–4 | Dusk and night tags |
| 5–7 | Interior, monochrome and duplicate export flags |
| 8–13 | Clarity estimate from 0 through 63 |
| 14–15 | Unmarked, shortlisted, cover candidate or rejected, in that order |

At least one subject and one lighting tag must be present. Any exclusion flag or a rejected review gives a score of −1. Otherwise add 0, 20 or 40 points to clarity for the three eligible review states. The second stage maps negative scores to zero, groups 0 through 9 in band 1, 10 through 19 in band 2 and so on, capping at band 10. For example, a shortlisted skyline at dusk with clarity 15 scores 35 and gets key 4. Marking the same photo as a duplicate gives key 0.

## Two review sessions

Both sessions contain 24 to 30 complete frames. Neighbouring exposures in a roll share subject and lighting tags. The ordinary session keeps a contact sheet of 192 to 252 photos open. Between refreshes, the editor changes a tag or review state on a selection, or updated previews revise clarity. Each selection spans one to twelve consecutive photos.

The adverse session pages through newly imported rolls with 156 to 240 photos per page. Sometimes the last row of twelve thumbnails remains visible at the top of the next page. The shift defeats reuse by position even when those photos recur.

## Shortcuts and limits

The specialist keeps the previous frame and answer within one call. Equal frames can share an answer. Otherwise it compares blocks of 32 records from each end until a difference or overlap would occur. Equal ends can reuse their previous keys, even after a middle insertion or deletion, because the calculation depends only on each record. For one changed interval of length r in an equal-length frame, at most r + 62 records need reevaluation. Up to 31 equal records may remain at either boundary. Scanning for equality and copying the answer can still take linear work.

For the middle, the specialist builds two 256-entry tables once per call. The tag byte gives a zero or one gate. The review and clarity byte gives a final band, including zero for rejection. Their product is exact because an excluded tag always yields zero and qualifying tags never change the review points. The implementation separates the bytes of an unsigned short array in native byte order, translates each column and multiplies corresponding entries. Values outside the native storage range use scalar extraction.

An ordered mapping runtime can reuse verified equal ends for any pure item calculation with unchanged dependencies. It can also tabulate independent small fields when the filter and scoring rules establish the factorization. Scattered edits can leave nearly the whole frame to evaluate. Table construction, temporary arrays and copying may outweigh reuse on small sheets.

`check.py` verifies both generated sessions against fresh scalar evaluation and a separate field decoder. It also covers a hand-calculated example, every 16-bit word, signed inputs, changes at block boundaries, resizing and retained replies.
