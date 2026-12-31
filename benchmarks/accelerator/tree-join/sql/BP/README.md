# Grouped joins with materialized child summaries

The query builds one SQLite common table expression per nonroot table, visiting children before parents. Each expression groups rows by the key used to join its parent. It stores a count of matching combinations and the sum of their weight products.

For a fixed parent row, child choices are independent even when siblings share a key. Multiplying their counts gives the number of combinations. By distributivity, multiplying their weight sums and the parent’s weight gives the weighted total. Inner joins discard rows missing any child. Counts preserve duplicate choices, and groups survive when weights cancel. The root groups by the requested label and orders it numerically.

Materializing summaries avoids expanding the complete join. Grouping and temporary storage still cost work, including for keys no parent uses. SQLite must support `AS MATERIALIZED`. All intermediate counts, sums and products must fit signed 64-bit integers.
