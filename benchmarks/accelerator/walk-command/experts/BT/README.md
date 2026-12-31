# Seeking contiguous sprite frames

Every forward run ends by jumping onto a cycle. A sparse request inspects at most twelve approach frames and sixteen cycle frames. The average of the first and last cycle costs gives signed speed. At phase k of period p, cumulative sway equals the signed sway amplitude times `min(k,p−k)`. This includes the central pause of an odd final cycle.

When 28 times the query count exceeds the frame count, a reverse scan stores the remaining length and displacement of each run. Suffix differences handle partial runs. After a jump, the next run end reveals the cycle base. Adding the entry phase before dividing by the period accounts for either landing position.

The generated motion never exceeds 45 units per tick. Signed 64-bit arithmetic therefore covers a quadrillion ticks. Independent big integers hold the results. Work and storage are linear in frames plus requests.
