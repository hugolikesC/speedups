# Counting permits by available sides

Completing each square turns the plaza and stage tests into distances from integer centres. The plaza includes its rim, so its half-width is the integer square root of the squared distance limit. The stage excludes its rim. Subtracting one before taking the root enforces that strict inequality. A nonpositive stage limit covers no sections.

Each stage section removes one available side. Each section in the intersection removes one side that would receive the extra plaza allowance. Multiply all available sides by the street rate, then add the premium for the remaining plaza sides.

This method assumes the generated layouts. The centre and radius bounds keep both spans inside the promenade. Entrances lie within the outer nine percent at opposite ends, so they coincide only on a single section. An empty promenade requires no permits.

The calculation needs at most two integer square roots and no search or setup table.
