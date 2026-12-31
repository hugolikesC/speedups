# Destination lines across source directories

Suppose each directory scans its documents and reads each destination once per directed link. How many lines are read across all directories?

Match traffic to pages by document ID. Multiply each destination's line count by its incoming link count. Two source documents linking to the same page cause two reads, even within one directory. The sum measures lines read with repetition. Incoming counts combine sources, so the total cannot identify a single source directory's share.

The reference groups the shorter table by document ID, summing its fourth field. Each row of the other table contributes its fourth field times the matching subtotal. This preserves every pairing of duplicate IDs. A single row needs only a scan. Expected work is linear in both table lengths.
