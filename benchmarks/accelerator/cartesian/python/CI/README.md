# Summing independent products and streaming correlated columns

Every aggregate counts all row choices, including unused tables. Addition and subtraction therefore combine directly. When two factors use disjoint tables, multiplying their full sums introduces one extra factor of the total combination count. Dividing by that count is exact. Empty inputs return zero first.

A product of two columns uses a dot product for shared rows and separate sums for independent rows. For a single table, products with at least four distributed terms can stream the original arithmetic through aligned column iterators. This avoids building columns or expanding the product.

Other coupled products expand into monomials. Seven bits per field encode powers through 64, so adding codes combines exponents without carries. Matching terms merge before evaluation. Each distinct local product is summed over physical rows and cached for this call. Products of these sums include the multiplicity of unused tables.

Many distinct products can require repeated scans. Streaming can also miss cancellations that expansion would expose.
