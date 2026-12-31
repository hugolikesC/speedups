# Counting cabinet credits from the lot width

The lot polynomial is monic with integer roots marking its inclusive endpoints. Its discriminant equals the square of their difference. An integer square root therefore gives the span without rounding or finding either position.

Every lot with at least two cabinets supplies one free inspection set in each of two disjoint halves. Subtracting those two positions from the inclusive size gives a paid count one less than the span. A singleton supplies only one free set and earns nothing. An empty run also returns zero.

The hinge minimum is one minus the constant of the unit-slope quantity test. Meeting it pays retroactively for the entire run, including an exact tie. Both credits are calculated per door and then multiplied by the door count.

The calculation uses a fixed number of integer operations. It assumes the generated inspection placement and would need adjustment for arbitrary contracts.
