# Basketball play-in scores and next-round venues

A league desk publishes a list of next-round fixtures after every update.
Each play-in leader would host a seeded visitor. A tie leaves the host and
court open. The desk shows projections during play and marks a closed
scorebook separately, so even a closed tie leaves the venue undecided.

Each setup row contains the home and away club codes, visitor, next tip-off
in minutes after midnight, both possible courts and a byte log. Club codes
are unique across play-ins. A frame gives ordered log edits, new tip-offs
by row number and court replacements by club. Edits use half-open byte
offsets in the latest version of their log. Each reply lists every row in
setup order with its zero-based number, home minus away points, closed flag,
tip-off, visitor, host and court.

In a record such as `Q4 00:04 A2`, the side letter precedes a point value
from one to three or a non-scoring action. Only these adjacent scoring
pairs count. A trailing `!` closes the book. Each log has its own weighted
scan. The previous byte determines the sign of a scoring digit. Replacing
just the side changes the contribution of a digit outside the edit. A scan
can reuse unchanged stretches once their incoming state is known.

The margin and closing flag become watched fields alongside tip-offs and
courts. A fixture reads only the current leader's court. After a lead change,
the newly selected court includes any edits made while that club trailed.
All changes take effect before the desk publishes the frame.

The local feed sends appends and small corrections for three live games.
The turnover feed replaces whole fourth quarters for twelve games and
reschedules more fixtures. Large replacements reduce scan reuse. The direct
path counts six byte pairs in each edited log and rebuilds the cards.
Those built-in counts and simple list lookups can cost less than maintaining
scan trees and tracking field reads.
