# Ties at both key cutoffs

A batch can ask for adjacent key ranges over the same rows. Every copy of the shared key belongs to the range starting there. Processing ties in the wrong order can skip or double count an entire group.

In the five-row example, keys from −2 inclusive to 3 exclusive give three matches weighing 9. Two rows keyed 3 weigh 200 and −200. Including them changes the count while leaving the sum unchanged.

Other cases reverse rows and requests, split equal keys at position boundaries, and interleave empty rectangles. Both large batches repeat every cutoff inside each window. They ask for each half and its union separately. The maximum signed key always falls outside the permitted half-open ranges.
