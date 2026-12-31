# Which way through a diamond?

Two branches can share a start and finish without reaching each other. In the smallest diamond, vertex 0 leads through 1 or 2 to 3. Adding an edge from 3 to 1 lets 2 reach 1 while 1 still cannot reach 2. Caching an unordered pair would lose that distinction.

Six small cases ask every ordered pair, including each vertex paired with itself. Larger chains put reversed requests half a batch apart. Reversed layers, short cycles and a shared endpoint vary which directions work.

The last two cases share 240 requests on 4,096 relabeled vertices with loops and duplicate edges. One return edge makes the vertices between its endpoints mutually reachable. Breadth-first searches check how that edge changes a sample of answers.
