# Choosing a search direction for CI

I found no correctness defect by inspection in `native/reach/CI/candidate.rs`. Backward bucket filling preserves request positions. Transposition exchanges path endpoints. Each root has distinct signed marks within the 8,192-vertex limit. Marking the root covers zero-length paths. Counting distinct outstanding goals permits early exit. Queue exhaustion settles misses.

Grouping shares searches across repeated endpoints. In `worst.py`, each of k jobs triggers a private publisher producing two artifacts and a shared validator with n − 1 checks. Queries ask about each job’s own report and the next job’s log. CI prefers k sources to 2k targets. One miss per job forces k(n + 3) edge inspections.

At n = 4,096 and k = 512 this means 2,098,688 inspections. Reverse search needs two per target plus two passes over 6,143 edges for transposition, totaling 14,334. This excludes transpose writes, vertex initialization and request grouping. I did not compile or time CI.

Before choosing forward search, sum neighbor outdegrees over outgoing edges of distinct sources. Choose reverse if this exceeds twice the edge count. This adds 1,024 edge inspections here. If every goal is an immediate neighbor, forward search can finish without expanding the shared validator and transposition can waste work.
