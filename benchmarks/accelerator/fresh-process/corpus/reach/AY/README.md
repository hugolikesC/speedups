# Checking documentation after a section moves

Each request starts at a nested README and ends at a potential review page. Reversing Markdown links means a positive answer identifies a page that can reach the moved document through one or more original links. An indirect connection need not break.

If nested READMEs are absent, nested index files serve as move candidates. Among linking pages, prefer README and index files or pages opening with a level-one heading. If none qualify, allow all linking pages. Check the nearest ancestor overview first, then nearby pages in path order.

Sample up to 1,024 move candidates evenly. Take turns among them for 1,024 requests at most. Discard duplicate and self links. Retain up to 49,152 links in rounds across documents. Truncation can hide paths.
