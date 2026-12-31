# Sharing paths in a weighted successor graph

For one starting state, the solver records each distinct state and its cumulative departure cost up to the longest request or first repeat. The first 64 positions use local storage. A repeated state fixes the entire subsequent cycle. Short requests and self-loops can finish without a graph index.

For mixed starts, a forward walk stops on reaching any marked vertex. A mark from that walk identifies a cycle. Earlier marks identify shared paths. The solver groups requests by start and traverses incoming trees from each cycle position, skipping the preceding cycle edge. Each stack entry records the cost to reach that tree’s root. Subtracting ancestor costs answers walks ending inside the tree. Longer walks add complete laps and a difference of cycle prefixes.

Work and storage are O(states + queries). Simple paths cost at most 200 billion in magnitude. Two 64-bit words safely cover totals through 10²¹ including carries. Each result owns independent big integer storage. Keeping one result can retain the batch allocation.
