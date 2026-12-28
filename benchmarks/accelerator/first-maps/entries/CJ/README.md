# Stage workshop fabric panel yield

A workshop cuts rectangular panels for a set from fabric remnants. Each order asks how many identical panels fit in one remnant. The cutter first slices strips across the entire width. Each strip uses one orientation, and separate strips can use different orientations. The fabric has no directional pattern. Dimensions already include any allowances, the blade consumes no extra width and leftover pieces cannot be joined.

An order is a decimal integer with three four-digit fields, read from the right as scale, length and width in millimetres. Leading zeros are optional. A zero scale selects 100 mm. A panel measures two scale units by three. For example, 400 by 500 mm at scale 100 fits three panels. One 300 mm strip yields two panels and one 200 mm strip yields one.

The generator walks a 30-bit space with an odd stride. No code repeats before the entire space has been visited. The low 10 bits select the width, the next 13 the length and the last 7 the scale. Encoding scale 100 as zero preserves uniqueness because scales run from 48 to 175.

## Solving one order

Discard fractional scale units along each side. Every cut uses an integer number of units. A short strip consumes two units of length and yields the width divided by three, rounded down. A tall strip consumes three units and yields the width divided by two, rounded down. The direct calculation tries each possible count of tall strips and fills the remaining length with short strips. That covers an optimal layout for every tall count.

## Skipping the enumeration

Less than two units of length cannot fit a strip. For longer remnants, three short strips and two tall strips both consume six units. Compare their yields once.

- If the three short strips do at least as well, replace every pair of tall strips. With even length, a single remaining tall strip would displace two short ones whose combined yield is at least as high under this condition. With odd length of at least three, one tall strip replaces one short and uses the spare unit. A tall strip always yields at least as much as one short.
- Otherwise, replace each group of three short strips by two tall ones. At most two short strips remain. Start with as many tall strips as fit. Two spare units fit one short strip. One spare unit gives the option of replacing one tall strip with two short ones. Keep that exchange only when it helps. With no spare units a short strip would cost at least one tall strip per short and cannot improve the count.

The batch calculation therefore uses a fixed number of arithmetic operations per order. For batches of at least 32 it also caches repeated order numbers for the duration of the call, using space proportional to distinct orders. The threshold is a heuristic. With unique orders the cache costs space and lookups without saving any calculations. Short remnants can make direct enumeration cheap. Allowing mixed orientations within a strip or unrestricted two-dimensional layouts would change the problem.

The checks include a separate recurrence over available length, hand-calculated layouts, full batches of 8192 distinct orders, reorderings, duplicates and mixed batches.
