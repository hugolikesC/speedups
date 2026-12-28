# Net catalog stock across five warehouses

A distributor pools stock across five warehouses. Each catalog row gives the product code, the number of individual units per case and five pairs of case counts. The first count in each pair is physical stock. The second is the quantity committed to orders, including backorders. A negative result means a shortfall. A surplus at one site can cover another site's shortage.

The printable ASCII export uses a P followed by 13 product digits, a two-digit pack size from 01 through 99 and a series of five space-separated pairs. Vertical bars separate the three fields. Each pair contains exactly three digits, a slash and three digits. The generator assigns each seed a separate block of 8192 product codes.

For example, a row with 12 units per case and these warehouse counts has 48 cases on hand and 14 committed. Its net balance is 408 units.

    P0000000000001|12|014/003 021/007 000/002 008/000 005/002

## One conversion for all ten counts

The single-row calculation parses each pair, adds the five differences and multiplies by the pack size. The batch calculation replaces each slash and space in the last 39 bytes with a zero. Reading that string as one decimal integer puts the ten counts in base 10000, with the last booking in the units position.

Modulo 10001, the base is equivalent to minus one. The powers therefore alternate signs. The integer has the same remainder as total bookings minus physical stock. Each side totals at most 4995 cases, so adding 5000 before taking the remainder puts the signed difference between 5 and 9995. Subtracting this remainder from 5000 recovers the exact net balance, including shortages.

Each call builds its translation table and computes one balance per distinct row. Dictionary insertion order gives the output directly for distinct rows. When rows repeat, lookup restores their original positions. A revised count for the same product is a separate row.

This shortcut assumes the specified widths, separators and five sites. A sixth site could make the signed difference ambiguous. For very small batches, table construction and grouping can cost more than parsing the pairs directly. Grouping also consumes space proportional to the number of distinct rows.
