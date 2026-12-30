# Stable selection in bounded batches

Let k be the number of rows to return. Keep at most 2k records. When the batch fills, sort by primary key. Only a tie crossing the cutoff needs secondary scores to decide membership. Save those scores and retain the first k records. A later row matching both cutoff keys loses on arrival order.

Finish by resolving each primary tie touching the output. Stable sorts preserve complete ties. For one winner, use a running minimum.

Even one enormous tie needs only 2k records and O(k) extra references, excluding key contents. For identical key pairs and k at least two, each arrival after the first 2k takes two primary comparisons and one secondary comparison. Descending scores can force repeated sorting. A full ranking pays for the extra records.
