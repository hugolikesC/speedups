# Can readers get back to the README?

Each request asks whether following directed Markdown links from a file can reach the top-level README.md. If absent, the shallowest files take priority, favoring README.md and then index.md regardless of case. A lone file reaches itself in zero steps.

We check every other file up to 1,024 requests. For larger collections we split those files in path order into 1,024 balanced blocks and choose the longest file in bytes from each. Ties favor earlier paths. Short pages may be missed.

Above 49,152 links we remove self-links and duplicates, then share the budget among files, keeping both ends of long lists in supplied order. Trimming can hide a route. A positive answer always identifies a reachable entry page in the original graph.
