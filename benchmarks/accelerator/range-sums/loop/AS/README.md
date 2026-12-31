# Sizing candidate scores for missing movie frames

A restoration tool masks each possible contiguous gap in every window of an n-frame clip. A visible frame must remain on each side. The tool stores one header per test, one row per missing frame and one score for each missing frame paired with each visible frame in the window. The seed sets their byte sizes. Totals exclude footage, padding and compression.

Four frames give two three-frame windows and one full window. Together they produce five headers, six rows and fourteen scores.

For n ≥ 3, reserve one frame before, inside and after the gap. Distributing the remaining n − 3 frames among these segments and the two outer margins gives C(n + 1, 4) headers. Marking a missing frame splits the middle segment, giving C(n + 2, 5) rows. Marking a visible frame too splits either side, giving 2 C(n + 3, 6) scores.
