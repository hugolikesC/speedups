# Rental-days for a fixed equipment fleet

A hire desk runs 72 floor scrubbers in two pools. Short contracts last two days and long contracts last three. Every return spends the next day in cleaning and charging before the machine goes out again.

The first seven fields count machines by contract day or service stage. The last counts rental-days since reporting began. Each tick credits one rental-day per machine on hire that morning, then advances both pools simultaneously within their respective cycles. An initial snapshot can include contracts already underway.

After twelve days all stage counts return to their original positions. Each short-contract machine has contributed eight rental-days and each long-contract machine nine. After t days every transformation coefficient is at most max(1, t), requiring at most 50 bits through 10¹⁵ days. The model assumes immediate rebooking, fixed pool membership and no breakdowns.
