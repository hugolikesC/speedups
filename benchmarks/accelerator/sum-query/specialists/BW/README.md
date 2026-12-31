# Rehearsal balances from two suffix sums

The solver assumes the fixed tables and field order of the theatre query.
Scenes give cast size, minutes, stipend and budget. Sessions give an ID,
rent per minute, booked minutes and equipment fee. Coaches give a call
fee, cast limit, preparation minutes and minute rate.

Group sessions by booked minutes, counting rows and adding rent for the
whole booking plus equipment. Group coaches by cast limit, summing counts,
call fees plus preparation costs, and minute rates. Accumulate each index
from its largest key down. A lower bound includes exact fits.

For each distinct cast size and duration, multiply the two eligible counts.
Each session cost repeats for every coach. Each coach's fixed charge and
rate times scene minutes repeat for every session. Subtract these charges
from the pair count times each scene's budget after stipends.

For N rows, K distinct supply keys and P distinct scene profiles, expected
work is O(N + (K + P) log(K + 1)) with O(K + P) storage. One scene needs
only two filtered scans.
