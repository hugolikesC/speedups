# Skipping lines in a circular bulletin

Removing the first word leaves a fitting suffix. On an unrolled bulletin the next break therefore never moves backward. Advancing one bulletin shifts that break by exactly one bulletin. Each destination’s predecessors form one circular run, so a cursor replaces its reverse adjacency list.

At most 46 words fit per line. After trivial cases, direct walks are limited to n/46 lines per request and n steps overall for n words. Longer requests are grouped by starting word. One traversal per component records cycle prefix sums and walks incoming trees iteratively. Prefix differences and whole cycles recover adjustments in request order.

Normal spacing adds three pixels per gap, at most 135 pixels. Unused space before that adjustment is below 112 pixels. Larger weights can use arbitrary precision for final products. Work and storage are linear in words plus requests. Arbitrary successor order is unsupported.
