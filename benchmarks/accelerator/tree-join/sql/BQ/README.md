# Grouping a tree join in SQLite

The statement summarizes each nonroot table and its descendants in a common table expression. Only three columns pass to the parent. They hold the joining key, number of matching row combinations and sum of their weight products.

At a leaf, counting rows and summing weights gives both statistics. For a fixed parent row, each child supplies at most one summary. An inner join removes the parent if a required key is absent. Otherwise child choices are independent, even when siblings use the same key. Their counts multiply. By distributivity, multiplying their weight sums by each other and the parent weight gives the total contribution. Grouping adds these contributions across duplicate rows and preserves groups whose weights cancel.

Only the root requests sorted output. SQLite may still build temporary indexes or sort groups. Every intermediate count, product and sum must fit a signed 64-bit integer.
