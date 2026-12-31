# Minimum parent path bytes for links to shallower pages

How many bytes would an index need for parent directory steps if each source page linked to every shallower target? The two layout inputs supply candidate sources and destinations independently. They describe possible links. Actual link records carry directory identifiers without depths.

For a conventional relative path, each forced upward step adds three ASCII bytes for `../`. A source at depth five linking to a target at depth two needs at least nine such bytes. A shared ancestor above the target directory can require more. Filenames and downward steps are excluded.

The reference counts rows at each depth and visits depths in ascending order. It multiplies source depth by the number of shallower targets, subtracts their depth sum and weights the difference by source frequency.
