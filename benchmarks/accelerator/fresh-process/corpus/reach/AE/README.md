# Can readers get back to a folder index?

Each request asks whether following Markdown links from a page can reach one index in its folder or an ancestor. A true answer permits several hops. Nonblank pages named README, index, _index, summary, contents or toc qualify regardless of case. Other pages can introduce a namesake folder, as guide.md does for guide/. These conventions can miss custom navigation. Pages never target themselves.

Requests follow source order, nearest folder first. Above 1,024 pairs, take one midpoint per equal interval. Without eligible pairs the batch is empty.

The graph retains original IDs and links through 49,152 edges. Above that limit, skip self-links and repeats, taking one destination per source per round in input order until full. Removing distinct links can turn a reachable route into a miss.
