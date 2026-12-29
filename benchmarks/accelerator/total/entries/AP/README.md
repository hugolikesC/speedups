# Index a page when its keys recur

Short jobs use nested maps. Larger jobs sample both ends and every 32nd interior position on pages of up to 2048 items. Raw and prepared keys get independent decisions, so a repetitive suffix can share work after a unique prefix.

Each stage keeps one unindexed page of direct results. Two shared sample keys trigger indexing of that page. An exactly repeated page can reuse the whole answer immediately.

When few keys dominate the sample, the stage computes missing sample answers and tries expanding the page by lookup. A failed lookup triggers grouping of all page keys. Only missing entries require callbacks during grouping. Expansion restores every position.

Tables last one call and can grow linearly. Unique inputs pay for samples and temporary tuples. If every sampled position is distinct but all intervening positions repeat one key, the method can miss almost all reuse.
