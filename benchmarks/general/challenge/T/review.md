# Keep the first rejection in a rotating filter order

A rejection can certify something extra. If it is the **first** failure
in the current order, that row has already passed every preceding stage.
Move the edited stage to the end. Its former rejects need only traverse
the stages that followed it. Everyone rejected elsewhere keeps the same
first failure among the untouched stages. Test the replacement on the
survivors and previously accepted rows to restore the invariant.

This transfers to conjunctions of pure independent tests with one rule
replacement at a time. With m stages, releasing r rows from zero-based
position j requires at most r times (m − j − 1) other tests. Removing
the last stage requires none. The competitor still partitions all final
candidates on each change, moves up to m stage references, and produces a
complete byte frame. A long run changing the same rule can favor the
submitted method, which defers partitioning.

**The strongest challenge is dense acceptance.** Few rows have any
rejection to reuse. For delivery regions, if at least half the initial
disks cover the entire point bounding box, the competitor stores
per-disk exclusion masks. A disk covering the farthest box corner
relative to its center covers every point. Only disks failing this test
need individual distances. A changed mask triggers a new union. This
shortcut assumes exact squared distances and fixed coordinates. Outliers
can make the box loose, and the initial density may not persist.
