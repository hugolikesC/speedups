# One word per vertex for direct reachability

Each request starts a fresh search along outgoing edges. Equal endpoints succeed by the empty path. A different target is unreachable from a source with no outgoing edges. Both checks precede allocation.

The first remaining search allocates one 32-bit word per vertex. The upper half stores the request number starting at one. The lower half links to the previous stack top, with 65,535 marking the end. Both fit the limits of 8,192 vertices and 8,192 requests.

Every old word is smaller than the current request number shifted left by 16 bits. This makes leftover links harmless after an early exit. Marking on discovery prevents duplicate pushes through parallel edges or cycles. Finding the target proves a path. An exhausted stack means every reachable vertex was expanded.

The array uses at most 32 KiB. Without a reachability index, repeated searches can each cost O(V + E).
