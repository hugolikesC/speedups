# Carton line work orders and guide changes

A packing line runs its queue in dispatch order. Each work order requires narrow (N) or wide (W) carton guides. After each full plan export the planner needs the order count in each family, the opening and closing settings, and the number of changes in each direction. The first order sets the opening position without counting a change.

## Input and turnover

A record starts with byte 30 followed by the ASCII family letter. Commas separate the header, order number, part number and quantity. A line feed ends the record. The generator batches new orders by carton family.

Each seed produces five shifts of seven snapshots. Each plan holds 320 to 480 orders. Between updates the line completes 40 to 65 percent of the queue, rounded down. The planner inserts four to twelve urgent orders ahead of the remaining work and adds new lots at the end. Four shift boundaries replace the whole queue. Only complete byte strings reach the reader.

## Exact byte semantics

A header is any adjacent pair of byte 30 and either N or W. All other bytes are ignored for counting. A header counts even if the rest of the line is incomplete. The remaining fields never contain byte 30 in a generated plan. This rule allows arbitrary fragments and does not validate order details.

The eight result fields, in order, are the first and last raw byte, the first and last family, the N and W order counts, then the N-to-W and W-to-N change counts. Each of the first four fields is a one-byte string or empty bytes when absent. For example, the family sequence N, W, W, N has two orders of each kind, one change each way and N at both ends.

## Combining fragments

`scan(data)` extracts the family stream and counts both directions. An occurrence of NW cannot overlap another NW, and the same holds for WN. For `merge(a, b)`, the last raw byte on the left and the first on the right determine whether one extra header crosses the cut. The only new changes are in the sequence formed by the left's last family, that optional header and the right's first family, omitting missing entries. The empty fragment is an identity. This reconstruction is exact for concatenation, so either association of three summaries gives the same answer.

## Manual implementation and limits

`special()` binds a regular expression matcher for the two-byte headers. Each `apply(data)` extracts the family bytes afresh. It counts W orders and NW pairs. The stream length supplies the remaining order count. Direction changes alternate, so the WN count equals the NW count plus one if the stream starts wide and minus one if it ends wide.

The manual reader takes linear work in snapshot length and temporary storage proportional to the number of orders. It retains no earlier snapshot. Each merge uses only boundary bytes and integer counts. Large replacements can leave little shared content between exports.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare both seeds with a separate byte decoder, exercise arbitrary binary fragments, split headers and three-way merges, and verify retained answers after later calls.
