# Time at each signed load

Two lists hold references to the same events. One orders starts and the other orders stops. The sweep charges each elapsed span to the load before its next boundary. Tied boundaries consume no time, so temporary loads never appear. A sentinel at the horizon includes any final idle span.

For larger batches a bounded table first combines changes at shared endpoints. A change of weight w at time t contributes w from t to the horizon. Summing those contributions reproduces the prefix exactly. Dispersed endpoints can make this preliminary scan wasted work.

The endpoint table holds at most 2,049 keys. The duration table flushes after 4,096 distinct loads. Sorting partial totals combines repeated levels across flushes. Dictionary operations take expected constant time. Collisions can increase costs but both table sizes have fixed limits. Sorting takes O(n log(n + 1)) time and storage is O(n + 1), independent of the horizon.

Run `python3 -IBS -bb check.py` for independent comparisons.
