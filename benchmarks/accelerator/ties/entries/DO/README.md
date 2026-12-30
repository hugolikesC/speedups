# Find the ties that matter

Compute primary keys once. For one result, only the minimum primary group can win. Strictly ordered keys permit a slice or reversal. If all primary keys agree, a stable secondary sort suffices.

Otherwise, sort input positions stably by primary key. Extend the requested prefix through its final tie so every possible winner remains eligible. Compare adjacent primary keys and pass only matching positions to the loop. It groups consecutive matches, orders each group by secondary key and trims the result. Equal secondary keys retain their original order.

Saved keys and positions need linear space. Even a small limit above one can require a full primary sort. Many short ties add work per group, especially when both callbacks are cheap.
