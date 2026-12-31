# Can readers reach the benchmark pages?

Each request asks whether a reader can follow directed relative links from a documentation entrance to a different benchmark page. A true answer establishes a path of any length.

Entrance names include README, index, contents, overview and getting started. Names come from filename stems or the first single-hash heading within 4,096 bytes. Benchmark, benchmarks or benchmarking in a path or that heading identifies a destination. These naming conventions can miss relevant pages.

Shallow entrances rank first, then those linking to more distinct pages. Up to 16 entrances share evenly spaced destinations in path order. Few destinations allow more entrances within 1,024 pairs.

Above 49,152 links, pages take turns keeping distinct outgoing links, skipping self-links. A missing path in this reduced graph may exist in the original.
