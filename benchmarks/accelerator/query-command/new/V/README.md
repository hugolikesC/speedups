# Printing a score packet for each music stand

A community orchestra runs rehearsals at several sites. Each stand requests a packet of scores for one instrumental part. Several stands can request the same packet. The query totals the printing bill in whole cents.

Each row in `stands` gives the packet ID, copies requested, and the site's black and colour prices per printed side. A row in `scores` gives black sides, colour sides, packet ID and binding charge per copy. Every matching score is printed for each requested copy. Identical orders still represent separate stands.

The generator averages about five stands and five scores per packet as the tables grow. Sites have five possible price schedules. Scores with at least eight printed sides cost 15 cents per copy to bind. Equal table sizes simplify scaling. The model omits existing stock and volume discounts.
