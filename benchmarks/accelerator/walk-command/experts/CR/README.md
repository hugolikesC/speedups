# Exact totals for ride display previews

A preview advances through consecutive frames. The first title can skip the alternate title to reach the reveal. After that, a backward edge repeats a contiguous suffix. Posters stay on one frame. The solver relies on these transitions.

On demand, it records the exclusive end of each uninterrupted run and the signed cost from each frame through that run. An end fits in 18 bits and is always positive. The remaining bits of one 64-bit word hold the cost, leaving zero available for an unseen frame.

A difference of suffix costs gives any partial run. Division counts whole repeats and locates the next frame. The solver combines signed costs in 128 bits and gives every answer independent big integer storage.

Each frame enters the index at most once. Total time and space are linear in frames plus requests.
