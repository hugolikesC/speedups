# Goal difference from fixture board rows

A standings calculation needs each home side's contribution to goal difference. A completed fixture arrives as a 15-byte ASCII row such as `E0017-W0294 3-1`. The east club is at home and the west club is away. Each club has a division letter and four digits. Each score occupies one digit. This example contributes 2 to the home side. A draw contributes zero and a loss contributes a negative number.

The synthetic draw advances through two separate lists of 10,000 club codes. The steps 137 and 673 are each coprime to 10,000. Neither side repeats within the requested 8,192 fixtures, so all rows are distinct. The seed determines both starting positions and a shift among the 25 score pairs from 0-0 through 4-4. The conversion itself handles all single-digit scores.

Subtracting the two ASCII digit codes cancels their common offset. The batch path joins the rows once, takes the home and away score columns with stride 15 and maps integer subtraction over them. Both columns retain row order, including every repetition. This avoids a Python function call for each row without building a dictionary.

Below eight rows the implementation uses direct conversion to avoid column setup. This cutoff is a heuristic. A batch with matching endpoints gets a full equality count before a single answer can be repeated. Matching endpoints with different rows between them can make this extra pass wasteful.

Joining and slicing take linear temporary storage. Copying all the club codes can outweigh the saved calls, and frequent repeats of several different fixtures can favor a dictionary. The feed must exclude line endings and use exactly the stated layout. A two-digit score would shift subsequent columns.
