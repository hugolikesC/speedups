# Summing products without constructing row combinations

An empty table makes the answer zero. Fields from single-row tables become constants. Two factors that read disjoint tables can be summed independently. Each total includes every table, so multiplying the totals counts each joint contribution once per possible combination. Dividing by the combination count removes that duplication exactly.

For overlapping factors, distribute products over sums while keeping a sum or difference of two fields from one row intact. Sort factors to collect identical terms. Within each term, multiply fields from the same table before summing over its rows. Multiply these local sums across tables and include the row count of every unused table. Duplicate rows contribute separately.

Short loops handle products of up to four fields, pairs of binomials and repeated powers. A squared difference takes one scan. Other binomials can be distributed locally. Each distinct local sum is cached within the call. Many distinct products can require many scans, and high powers make integer arithmetic more expensive. For tiny inputs planning can dominate.
