# Bytes for two-hop reading bundles

How many raw bytes would a reader export if it packaged each directed two-hop walk separately? Each bundle contains the starting document, the intermediate document and the destination, in that order. A return to the start includes its bytes again. Duplicate links create separate choices. The total excludes compression, packaging overhead and reuse across bundles.

The first link supplies the first two sizes. The second supplies only the final size. The two bindings may contain different rows. A walk exists when the first target ID equals the second source ID.

The specialist groups the smaller table by intermediate ID. Each group stores a link count and a byte sum. Each matching link on the other side contributes its bytes once per group member plus the group sum.
