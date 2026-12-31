# People waiting at a theater box office

The report gives the number of ticks spent at each queue size, including time with nobody waiting. Each record covers one party of one to six people. It begins on arrival and ends when a window calls the party. People being served leave the count immediately.

Each performance has two to five windows serving a single line in arrival order. Some parties arrive before opening. Walk-ups mix with a rush centered six minutes before curtain. Larger parties take longer, and some customers need extra time to select seats. Logs are collected by window. A ten-minute break follows the later of curtain and the last sale.

The generator converts simulated seconds to the requested reporting grid by rounding both endpoints down. Brief waits can disappear on coarse grids. The model excludes abandonment and staff breaks during sales. The direct histogram uses one array entry per tick plus an end marker.
