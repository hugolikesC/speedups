# Cinema playlist drift by consecutive card ranges

A cinema rotation occupies consecutive card numbers. Its last card returns to its first. A welcome sequence of at most four cards can lead to a sponsor break of at most five. Both jumps point to earlier ranges. After nine plays every display is in a rotation of at most 120 cards.

The specialist plays short requests directly. For sparse long requests it follows nine cards, locates the rotation and sums local slices. Larger batches share a prefix sum P of signed milliseconds and one descriptor per range.

A rotation uses division with remainder to count laps and locate the next card. When a range ending just before e jumps to d, it inherits the destination’s descriptor. Adding d − e to its position shift and P(e) − P(d) to its cost accounts for that jump, including negative drift.

Setup and storage are linear in playlist size. Each indexed answer takes constant work. The method assumes this specific playlist layout.
