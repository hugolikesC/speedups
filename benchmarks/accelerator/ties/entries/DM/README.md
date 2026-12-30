# Stable ranking in sorted blocks

Store each primary key once. Sort positions in blocks, carrying the requested prefix and one extra position forward. A later key at or above that extra key cannot displace any of the retained positions in stable primary order.

If the last requested position ties the extra one, recover the entire tied group from stored keys in input order. Sorting each tied group by its secondary key then preserves complete ties. A large final group can use the same block method.

A limit of one uses minimum selection. Capping the limit at the input size keeps huge requests to one primary sort. Storage is linear. Many small tied groups and repeated scans of large ties can make sorting key pairs directly preferable.
