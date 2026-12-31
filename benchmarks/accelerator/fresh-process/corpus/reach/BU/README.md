# Can readers navigate between related pages?

Each pair asks whether a reader can follow links from one page to the other and back, with separate answers for each direction. Compare neighboring pages in each folder and identically named reports in sibling folders. Path order approximates tutorial order. Empty pages and those containing only ASCII whitespace remain in the graph but cannot be endpoints.

Split 512 pairs evenly between these two categories when possible, sampling at regular intervals. Spare slots go to the larger category, then to other consecutive pages in path order.

Keep all links through 49,152 edges. Above that limit, skip duplicates and self-links and take one new destination per page per pass in document order until the budget runs out. A missing route in the clipped graph might exist in the full project.
