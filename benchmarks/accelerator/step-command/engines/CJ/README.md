# Checked affine schedules

Two fixed buffers let every row read the same previous state. Short runs advance directly. For longer runs, Try previews up to five periods to find repeated states or displacements.

If a period maps x to Ax + b, consecutive displacements obey D[k+1] = A D[k]. Once a displacement repeats, all subsequent displacements repeat in order. The engine adds the net change across complete cycles to the saved state at the matching phase.

Otherwise it composes one period in schedule order, skips zero factors and squares the map for each higher binary digit. It applies selected powers before walking any remaining steps.

A magnitude bound protects small dot products. Larger calculations check signed sums and products. If powering overflows, runs of up to 256 steps get a literal retry. Unresolved overflow requests exact fallback even when later cancellation could help.

For d fields, p phases and q periods, worst-case costs are O(d³(p + log(q + 1))) time and O(d²) space.
