# Framing a puppet duet

A puppet theater previews every compatible duet before choosing camera layouts. Each lead belongs to one production. Guests can appear in any production, but two control rods cannot share a socket. The stage has five sockets spaced 180 millimetres apart. A puppet’s visible center may sit to either side of its rod.

Each layout specifies a production, horizontal focus and frame count. Each puppet has several poses with the same horizontal center. The editor plays the entire shot for every pairing of poses. Distinct catalog entries count separately.

The query sums squared horizontal distances from the duet midpoint to the focus over all preview frames. Measuring in half-millimetres makes every midpoint exact. Longer shots and more pose combinations contribute more to the total. Comparing catalogs of different sizes would require normalizing by frame count. The model ignores occlusion and vertical alignment.
