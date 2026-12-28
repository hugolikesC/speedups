# Which two shots will take longest to finish?

A studio monitors four foreground renders that share two animated background plates. At each poll the board shows every layer's estimated remaining seconds in export order, followed by the foreground IDs of the two shots with the longest estimated waits. It ranks by whole minutes rounded up. Ties favor the earlier shot in the production plan, even if the export order changes.

The plan lists at least two shots, each with a unique foreground ID, a background ID and a fixed final compositing duration in seconds. Every poll supplies one complete byte sheet per layer. Each byte represents a tile. A dot means complete. Pending proxy, shaded and volume tiles use P, S and V and cost 1, 4 and 12 worker-seconds respectively. Each layer has four dedicated workers. Dividing the total work by four and rounding up gives a throughput estimate that ignores worker imbalance.

Each layer has its own `documents` pipeline. The three counts add across any byte split. Its `then` step converts totals to seconds after merging, since rounding each fragment separately could overcount. Equal sheets can reuse counts, and local edits may leave entire blocks intact.

These seconds become the fields of a single `watch` program. A shot reads its foreground and background estimates, takes the longer parallel wait and adds the compositing duration. A shared plate update can affect both shots using it. The next `then` rounds to minutes before `top(2)` selects plan positions. The board converts positions back to IDs.

Each stream includes eight polls of six layers with 144 pictures and 32 tiles per picture. Local polls complete contiguous picture ranges on a few layers. Turnover polls replace all sheets with new render revisions. The ordinary implementation uses three built-in byte counts per sheet and a stable sort of the shots. These operations are cheap. Checking for reusable blocks, recording field dependencies and maintaining a ranking can cost more than fresh calculation, especially when every sheet changes.
