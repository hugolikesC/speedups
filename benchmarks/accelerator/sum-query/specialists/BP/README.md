# Office lighting budgets by brightness threshold

This solver assumes the fixed lighting query. Rooms contain fixture count, existing lumens, annual hours and budget. Panels contain lumens, watts, price and mount. Bids contain mount, visit fee, minutes and rate. The mount must match exactly and the panel must be strictly brighter.

For each mount, sum the bid count, visit fees and products of minutes and rate. A panel contributes those fees and labor charges once, plus its price and watts multiplied by the bid count. Combine these contributions by output level.

Group rooms by existing lumens, accumulating count, budget, fixture count and fixture-hours. Visit thresholds from brightest to dimmest, admitting each qualifying panel level once. Every room in a group sees the same offers. Multiply summed budgets by offer count, subtract visits per room and installed cost per fixture, then convert cents to thousandths and subtract 23 per watt-hour.

For N total rows, R distinct room levels and P panel levels, expected work is O(N + R log R + P log P). Storage scales with distinct mounts and levels.
