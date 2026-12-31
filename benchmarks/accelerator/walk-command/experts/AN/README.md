# Totals for a lighting drum

Each scene occupies at most 528 consecutive positions. Its ring advances by one in either direction with wraparound. Each opening strip advances by one and then jumps directly onto its ring. Consequently the first link that does not advance by one always lands on a ring.

On first use, index the ring and any requested strip. Store the signed energy from each cue through the end of its run in playback order. Subtracting the destination suffix from the starting suffix accounts for a partial run. On the ring, divide the starting offset plus remaining ticks by the ring size. The quotient counts boundary crossings, each adding one ring total. The remainder locates the destination.

Time and storage are linear in positions plus requests. Suffixes fit signed 32-bit integers. Lighting totals fit 64 bits. Larger departure charges on this layout can trigger exact big integer multiplication.
