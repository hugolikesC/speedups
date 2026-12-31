# Replenishing postcard paper after two shifts

A print shop makes lots of 500 postcards, four per sheet. Each lot takes 125 usable sheets and three setup sheets. Starting the press costs six more sheets per shift. The ledger opens after two completed shifts.

The shop receives today’s paper, moves tomorrow’s delivery forward and orders exactly the amount it will consume. That replacement arrives two shifts later. The new order therefore gives both the stock deduction and, after subtracting usable sheets, the waste increment. Cards and waste are cumulative counts.

Stock plus both pending deliveries stays constant. A negative stock balance represents a projected shortage. The forecast ignores supply delays and assumes production can continue.

Lots per shift grow by a fixed increment. The next t shifts produce `t * lots + growth * t * (t - 1) // 2` lots. Balances grow at most linearly and cumulative output at most quadratically. Through 10¹⁵ shifts every transformation coefficient fits in 108 magnitude bits.
