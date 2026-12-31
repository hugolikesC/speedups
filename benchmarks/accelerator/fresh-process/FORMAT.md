# File format

One file contains a complete batch. Every integer is little-endian. A header consists of the four bytes `SB01`, one four-byte operation code, the data length n (u32) and the request count q (u32). All positions and labels start at zero. Intervals include their lower limit and exclude their upper limit. Follow the header with all the data, then all the requests. No padding or trailing bytes.

| Operation | Data | Request | Answer |
| --- | --- | --- | --- |
| RECT | n pairs (key i32, weight i32) | l u32, r u32, low i32, high i32 | count u32, total weight i64 |
| TEXT | n raw bytes | l u32, r u32, size u8, then size raw bytes | count u32 |
| PATH | n adjacency lists, each a degree u32 followed by that many vertex IDs u32 | source u32, target u32 | one byte, 1 for yes and 0 for no |
| SPAN | n values i32 | l u32, r u32 | minimum i32, maximum i32, sum i64 |

For RECT select positions in [l, r) whose keys fall in [low, high). If low is at least high the answer is (0, 0). For TEXT count overlapping exact matches wholly within [l, r), including occurrences containing zero bytes. For PATH test directed reachability, allowing zero edges. Self loops, repeated edges and cycles are legal. For SPAN use the same position interval and encode an empty span as (2147483647, -2147483648, 0). The Python representation of that answer is (None, None, 0).

The complete output is the concatenation of the answers in request order with no header, one answer for each request, even when two are identical. Return an empty byte stream when there are no requests.

## Limits for this experiment

* n up to 131,072 records or bytes and q up to 32,768 requests. For graphs n and q are each at most 8,192 and there are at most 49,152 edges.
* Positions satisfy 0 ≤ l ≤ r ≤ n. Vertex IDs are less than n. With zero vertices there are no reachability requests. Word length is 1 through 64.
* A file is a trusted test fixture with valid lengths and values. Algorithms get no application name, seed, profile or winning method from the harness. No preprocessing files or sidecar indexes accompany a job.

These limits bound all sums within a signed 64-bit integer. They also bound output size and keep an all-pairs reachability bitmap within 8 MiB, before auxiliary data structures.
