# Exact jumps from complete periods

Short schedules run directly. Small dense updates use explicit products and additions, with all outputs reading the old state. A scalar period reduces to one scale and offset.

For longer runs, sample at most d + 2 complete periods in dimension d. A period maps x to Ax + b. Subtracting two states cancels b, so every positive order of finite differences advances under A alone. Repeated increments therefore repeat forever, and a zero difference stays zero. The solver sums repeated increments or extends the remaining differences with exact binomial weights.

Three equally spaced states with equal displacements establish constant drift at that stride. Any leftover periods act affinely on this progression. All comparisons use complete vectors.

Otherwise the solver composes the steps in order and squares the period map for the remaining rounds. Rows with one source can follow indices directly. Finally it runs the partial period. Failed probes add setup. Dense powering costs cubic work per exponent bit, with larger integers increasing arithmetic costs.
