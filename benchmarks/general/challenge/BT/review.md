# Challenging byte-map composition

The submitted approach transfers to ordered pipelines of deterministic operations on a small state space, especially with local edits. Its strongest limitation is **paying for an entire transition table when the operation has a smaller exact representation**. A scalar query on a clamped schedule needs only three integers per composed interval. A transfer moves a single group of origins.

The independent competitor uses three representations.

- **Charge** stores a shift and the actual outputs at 0 and 255. Each interval maps x to the shifted x clipped between those outputs. Appending an addition shifts and clamps both ends. Prepending one clips the new shifted endpoints to the old range. The suffix thus accepts the unclipped output of the edited addition and saturates it correctly.
- **Transfers** keep a bitset of origins per depot at a moving cut, a suffix destination per depot and bitsets of final arrivals. Crossing a step saves one undo value. Removing or installing a redirect toggles just the moved origins at two final destinations. Equal destinations cancel. Population count and the lowest set bit answer the query, including an empty result.
- **Palette** uses a forward fold and immutable suffixes until the first backward edit. It then builds adjacent product levels and updates one pair per level, reusing the prior render for unchanged maps.

The first two methods use linear setup and work proportional to edit travel on a fixed byte domain. Alternating distant edits can make both lose to the submitted balanced tree. Palette reversal pays for two indexes and sacrifices locality on later short moves. Large pixel outputs can dominate either method. The representations are application-specific, so their results cannot establish a general speed ranking.

Run `python3 -B check.py path/to/trial.py` with the reviewed source. The checks compare every output and type, then recheck saved answers after other jobs.
