# Shared paths for deterministic workflow totals

Short requests and self-loops need no graph index. For sparse batches a probe follows at most sixteen departures, checking state identity before accepting a repeat. If a probe cannot finish, the solver builds a shared index for outstanding requests.

Each new walk ends at a known state or discovers a cycle. Reversing the incoming paths gives one tree per cycle vertex. An iterative traversal keeps the current path and each vertex's cost to the cycle. A request ending on this path uses an ancestor and a difference of costs. Longer requests use whole laps and two cycle prefixes. Request links preserve the original output positions.

Time and storage are O(n + q). The index reserves space for all n states even when few are reached. A simple path costs at most 2 × 10¹¹ in magnitude. Only the final lap multiplication needs wider arithmetic. On 64-bit machines two private words per answer cover the 10²¹ bound. Other targets use arbitrary precision directly.
