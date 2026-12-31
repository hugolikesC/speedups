# Collecting products before scanning rows

Expand the formula using integer arithmetic. Represent each product by a sorted tuple of table and field pairs. Repeated pairs retain their multiplicity. Products with the same tuple share one coefficient, so reordered terms can cancel before any scan. A field from a single-row table is already constant.

For each surviving term, take the factors belonging to one table, multiply them within each row and sum those products. This local sum is a moment. Cache it by field tuple separately for each table during the call. An unused table contributes its row count. An empty table makes the whole sum zero.

Independent choices across tables let us multiply the moments by distributivity. Taking products within one row preserves correlations between fields. Duplicate rows contribute separately.

Each distinct nonempty moment needs a table scan. Many different powers on one large table can require repeated scans. Large integer products also cost more as their bit lengths grow.
