# Preview bytes for a concert program

A layout test opens every nonempty excerpt of a concert program. Within each excerpt it highlights every possible nonempty run of consecutive pages, one run per preview. Highlighted pages appear in detail and surrounding pages appear as thumbnails. The test counts the total bytes sent to the viewer.

Each preview carries one header. Portrait images use three bytes per pixel. Thumbnails reduce both dimensions by four or eight. Every preview sends its own images without compression or reuse.

In a program with n ≥ 1 pages, four ordered endpoints define five gaps. Count the pages before and after the excerpt and take the three differences between consecutive endpoints. The gaps sum to n − 1. Every split gives one preview, so there are n(n + 1)(n + 2)(n + 3)/24 previews. Each gap averages (n − 1)/5 by symmetry. The middle gap plus one counts detailed pages. The adjacent gaps count thumbnails. An empty program sends nothing.
