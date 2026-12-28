# Refreshing breadcrumbs in a documentation editor

This application uses the **BZ** trial's `shuttle` operation. Each cell
stores the parent of one item. A preview displays the nearest three
ancestors for every item in ID order, starting with its immediate parent.
Home is item zero and points to itself, so a short path repeats zero.
The caller gets the initial preview and one complete preview after each
batch of writes, including empty batches.

Both cases start from the same seeded site with 201 items. It has a home
page, five guides, 15 chapters, 36 topics and 144 articles. Containers
start with at least one child. Each edit preserves the level of the moved
item. The original route swaps preserve a permutation. Here many children
share one parent. Moving a chapter can change breadcrumbs several levels away.

* The ordinary session has 48 edits. An editor moves an article, sometimes
  with up to three siblings, moves a topic between chapters, or moves a
  chapter between guides.
* The adverse session previews 16 candidate navigation layouts. Each draft
  assigns all chapters to guides, three per guide. Some assignments can
  stay unchanged. A few changed links can affect most of the preview.

## Specialist

`special` constructs immediate child sets from the initial links. Each
write updates the old and new sets and the parent array. After the batch,
it refreshes each changed node, its children and its grandchildren using
the final links. Siblings can share the same immutable answer tuple.

If a path changes, its first differing link starts at a changed node.
The preceding zero, one or two links are unchanged, so the final child
sets reach the affected item. Multiple visits produce the same result.
The argument also covers cycles, restored writes and self-links.

Setup and working storage are linear in the number of items. Each edit
uses expected constant work for set updates. Refresh work follows the
affected branches, with at most three visits per item per batch. Producing
a fresh frame also copies one reference per item. Batches with no effective
writes reuse the previous tuple. Broad moves, high turnover and the storage for
complete previews can limit the benefit of tracking dependencies.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
The checks compare all four methods with a separate three-step traversal
on seeds 1 and 2, nested moves and small graphs, including saved replies.
