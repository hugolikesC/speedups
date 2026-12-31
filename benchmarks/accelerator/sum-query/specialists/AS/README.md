# Net stock cost for stationery kits

The specialist fixes the original field order. Orders hold customer, kit, shipped and returned. Contents hold kit, stock code, packets and loose units. Catalogue rows hold stock code, packet size, cost and rebate. Matches require equal kit and stock identifiers respectively. Every physical row counts, including repeated catalogue entries.

For each kit sum shipped minus returned into Q. For each stock code sum cost minus rebate into U. Also sum each row’s packet size times its own net cost into P. Each component contributes

    Q * (packets * P + loose * U)

This distributes over matching orders and catalogue rows. Opposite unit costs can cancel in U while different packet sizes leave P nonzero.

A single component needs two filtered sums. Otherwise the longest table determines the final scan. For orders, precompute costs per kit. For catalogue rows, precompute packet and loose demand per stock code. For contents, apply the formula directly.

Expected work is linear under ordinary hashing. Filtering by component keys bounds dictionary entries by the two smaller tables’ combined sizes.
