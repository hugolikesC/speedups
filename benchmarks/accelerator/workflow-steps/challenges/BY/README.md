# When a swap becomes a fixed point

A walk charges its current state before it moves. On a swap, an odd final step charges the starting side. Even when a complete turn costs zero, the endpoint still depends on parity. Equal costs on both sides can hide a wrong endpoint.

Two cases share long approach paths, costs and requests. Changing just the outgoing edge of state 1 turns a swap into a fixed point. Answers agree through the first arrival there. Another case descends through odd costs, so the approach sum is a difference of squares. The fixed charge starts on the following move.

Five moves across a 5,001-state graph test setup overhead. Other cases include duplicate requests, merging refunds and totals beyond signed 64-bit range. The checker independently detects repeated states and skips whole turns with exact integer arithmetic.
