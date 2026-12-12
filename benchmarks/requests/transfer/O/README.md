# Automatic playlist preview

A radio editor previews 96 synthetic tracks. A track earns two points for
each completed listen and loses three for an early skip. Hidden tracks
never play. Offline previews also require a downloaded copy. The player
sorts eligible tracks by descending score, breaking ties by lower track
ID. It exports that order as one byte per ID.

The same position can refer to a different recording after any sync.
A caption combines a title and an optional studio credit. Unfilled slots
have a null caption and zero duration. Eight-position subtotals contribute
to the playlist duration. The header combines track count, running time
and the first caption. An empty playlist has a null header.

## Interface

`workload.cases(seed)["automatic-playlist"]` returns the initial inputs,
question count, recursive function and frames. Each frame supplies input
edits and an ordered tuple of question IDs. Apply the edits first, even
when no answers are requested.

Inputs start with seven columns of 96 values each, in order of completions,
skips, hidden flag, download flag, duration in seconds, title and studio ID.
The last 17 inputs hold 16 studio names and the offline flag. Counts range
from zero to a billion, durations from 1 to 86,400, flags from 0 to 1 and
studio IDs from 0 to 15 or null. Text fields hold up to 128 characters.

| Question IDs | Answer |
| --- | --- |
| 0–95 | Score by track ID |
| 96–191 | Eligibility as an integer flag |
| 192–287 | Caption by track ID, even for hidden tracks |
| 288 | Ordered playable IDs as bytes |
| 289–384 | Caption by playlist position |
| 385–480 | Seconds by playlist position |
| 481–492 | Eight-position subtotals |
| 493–495 | Playable count, total seconds and header |

## Direct implementation

`special(initial, count, compute)` implements this schema directly. Its
`apply(edits, requests)` records changed input indices during silent syncs.
On the next demand it updates affected scores and flags. An offline switch
rebuilds eligibility and metadata edits rebuild the captions. It sorts
visible IDs once, pads the order with an index for missing values and uses
the same permutation for both display columns. The full answer list
allows arbitrary questions in any order, including repeats.

Storage stays proportional to the catalogue size. A changed snapshot can
require a full sort even for a one-question request. The byte representation
limits track IDs to 0 through 255. The direct implementation assumes the
specific input and question layout above.

## Checks

Run `python3 -B -bb check.py` with Python 3.10 or later. Each seed has 120
frames with 35 full previews of 198 requests, 65 scrolling pages of 57,
six header-only pages and 14 silent frames. The full and scrolling views
request the focused track twice.

| Seed | Requests | Reached pairs | Membership changes | Order-only changes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 10,641 | 36,765 | 54 | 45 |
| 2 | 10,641 | 37,020 | 47 | 53 |

A fresh recursive memo counts each reached question once per frame.
Changes compare consecutive nonempty previews. A separate instance checks
all 496 questions at every step, outside these counts. Extra tests cover
zero or one visible track, tied scores and equal captions that shift to
different tracks. These figures describe the workload, with no timings.
