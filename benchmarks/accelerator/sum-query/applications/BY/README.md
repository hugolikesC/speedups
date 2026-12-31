# Pricing warehouse pick loops

A wave lists its release minute, tote requirement, distinct pick lines and unit count. A route lists its lock minute, distance in ten-metre blocks, crossing delay in seconds and shift. The wave must arrive strictly before lock. A cart with exactly enough tote spaces qualifies. Pickers must work the route’s shift.

Each cart supplies travel seconds per block, loading seconds per tote and a hire fee in cents. Pickers earn tenths of a cent per second. Their line and unit handling times vary with experience. The charge covers travel, crossings, loading, handling and cart hire.

The sum gives tenths of a cent across all eligible assignments, useful for comparing total quoted charges with an independent option count. Alternatives can reuse staff and carts. The model assumes all loops serve the same area and ignores competing reservations.
