Grouping identical rows is safe only when their multiplicity follows every calculation. In the fanout case, two root rows each match four rows on one branch and three on another. That makes 24 combinations for label −5, with a sum of −96. Adding branch counts or keeping one representative gives the wrong answer. Unused tables also multiply the count of choices.

Strict comparisons exclude a whole run of ties. Inclusive comparisons include every copy. A not-equal filter must subtract both the count and the sum of the excluded rows.

Two table positions can refer to the same tuple. Five rows in one group then yield 25 ordered pairs, including five diagonal pairs. A group whose contributions cancel must still appear.
