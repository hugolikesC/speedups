# Can readers navigate between related pages?

An editor wants to know whether readers can move between pages that share a neighbor. For pair selection, ignore link direction and exclude directly linked pairs. For each nonblank page, choose the first later nonblank page in relative path order exactly two hops away. If more than 512 pairs qualify, sample evenly across that list. Some collections yield no pairs.

Ask about both directions separately. A true answer means readers can follow outgoing links to the other page in any number of steps.

The graph drops repeated links and self links. Pages take turns contributing one link at a time in supplied order, up to 49,152 edges. Truncation can change which pairs qualify or hide routes. Answers describe the retained graph.
