# Popular keywords on a photo contact sheet

A photo browser shows the 16 most frequent keywords in the four visible
strips of thumbnails. The score of a keyword is the number of visible photos
that carry it. Scores belong to a fixed vocabulary of 4,096 numeric IDs.
The panel orders equal counts by smaller ID first.

The synthetic library has 12 albums of four strips each. A strip contains
14 to 24 photos. Each photo can carry several broadly used keywords, one
album keyword, one subject keyword specific to its strip, and an optional
detail keyword. The vocabulary is shuffled before those roles are assigned.
A single photo cannot contribute twice to the same count.

The initial scores describe the first four strips. Opening the panel asks for
a ranking without changes. The remaining requests model forward and backward
scrolls, jumps and refreshes. Each batch contains the new absolute counts
for just the IDs whose counts changed, including those that left the view.
The ranking function receives only the initial scores, the requested number
of places and one batch per call.

## Manual ranking

The panel keeps all scores and a dictionary for keywords present on at least
two photos. If that dictionary has at least k entries, no lower score can
place. With n IDs the ascending key for a repeated keyword is its ID minus
n times its score. One additional point outweighs any ID difference, and
equal scores preserve ascending ID order even when keywords leave and
reenter the dictionary.

A batch confined to lower scores leaves an existing complete shortlist
valid. Otherwise the panel sorts the repeated IDs by their keys. If there
are too few, a stable descending sort of all scores fills the panel, even
for negative values or a request for every ID. Returned tuples are immutable.

Setup takes linear time and space. A batch of b replacements takes O(b)
expected maintenance work. Rebuilding sorts r repeated IDs in O(r log r)
worst-case time, or all n IDs in O(n log n) on fallback. A fresh reply
copies k IDs. The subset offers little benefit when most scores exceed one
or very few keywords repeat.

Run `python3 -B check.py` with Python 3.10 or later. It compares every reply
against a stable full sort and checks ties, extreme scores, empty requests,
independent panels and saved answers.
