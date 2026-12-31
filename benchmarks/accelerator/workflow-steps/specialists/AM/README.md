# Indexing recurring jobs and rush releases

Each press has one recurring rotation. Within a rush queue every ticket except the last advances by one. The last returns to a lower numbered recurring ticket. Consequently the first transition that breaks consecutive numbering always lands on a rotation. Following that rotation once also reveals whether the starting ticket was itself recurring.

Store each recurring ticket's position and the signed paper savings before it. Extend those values backwards through unindexed rush tickets, subtracting one position and the outgoing cost per ticket. If a dispatch stops within the rush queue, consecutive numbering gives the endpoint and subtracting two stored totals gives its savings. Otherwise divide the adjusted position by the rotation length and combine complete turns with a prefix difference.

Short requests run directly. Sparse batches index only reached tickets. Expected time and space are linear in tickets plus requests. A policy that jumps between rush queues would invalidate the rotation test.
