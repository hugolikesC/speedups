# Reuse that can start halfway through a batch

A long request can begin with unrelated values and end with a small working set. This map checks for reuse throughout the request. Jobs shorter than 64 items take the direct path. For longer jobs an identity check on each item's type must establish a single exact type of int, str or bytes before any input comparison or hashing. Other inputs go directly to the callback in order.

## Choosing where to reuse

A constant batch needs one evaluation after a full count confirms equality. Otherwise each block of up to 1,024 positions has two cheap tests. A complete block equal to its predecessor can copy the preceding answers. Elsewhere, a sample takes adjacent pairs every 16 positions. A repeated sample value or a hit in the current table invites a closer look. If no block qualifies, one direct map handles the entire job.

A selected block tries the existing table first. On a miss, a dictionary collects distinct keys in first occurrence order. When more than seven eighths of positions would need new evaluations, direct mapping leaves the table intact for a possible return to familiar inputs. Otherwise only missing keys need evaluation. If adding them would exceed 3,072 entries, the table starts over with the current block.

## Correctness and costs

Sampling only chooses a strategy. Reuse always requires actual value equality. Pending direct blocks finish before any later callback runs. New keys are evaluated in encounter order, then the table supplies every position, including results of False or None. Only table reads are inside the missing-key handler. Each callback map checks its result length because StopIteration would otherwise end a map early.

The result takes linear space. The table lives for one call and leaves room for another 1,024 distinct keys in the current block. Sample and block buffers are bounded. With ordinary hash and comparison costs, the scan and table operations take expected linear work. Hash collisions, cheap callbacks and mostly unique requests can make this extra work a loss. Sampling can miss repeats between its pairs, and switching working sets can force refills. The checker covers mixed and hostile inputs, changing regions, collisions, callback order and error propagation.
