"""Three-level breadcrumbs for a documentation site during navigation edits."""

from random import Random


def label():
    return ("Edit article and topic placements in a documentation site",
            "Preview alternative chapter groupings across all guides")


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def shuffle(items):
        for i in range(len(items) - 1, 0, -1):
            j = draw(i + 1)
            items[i], items[j] = items[j], items[i]
        return items

    def parents(count, lo, hi):
        # Start every container with at least one child.
        choices = list(range(lo, hi))
        choices.extend(lo + draw(hi - lo) for _ in range(count - len(choices)))
        return tuple(shuffle(choices))

    def move(old, lo, hi):
        candidate = lo + draw(hi - lo - 1)
        return candidate + 1 if candidate >= old else candidate

    # Home 0, guides 1..5, chapters 6..20, topics 21..56, articles 57..200.
    initial = ((0,) * 6 + parents(15, 1, 6) + parents(36, 6, 21)
               + parents(144, 21, 57))
    current = list(initial)
    edits = []
    for _ in range(48):
        choice = draw(12)
        if choice < 8:
            page = 57 + draw(144)
            old = current[page]
            destination = move(old, 21, 57)
            selected = [page]
            if draw(4) == 0:
                siblings = [i for i in range(57, 201) if i != page and current[i] == old]
                selected.extend(shuffle(siblings)[:1 + draw(3)])
            batch = tuple((i, destination) for i in selected)
        elif choice < 11:
            topic = 21 + draw(36)
            batch = ((topic, move(current[topic], 6, 21)),)
        else:
            chapter = 6 + draw(15)
            batch = ((chapter, move(current[chapter], 1, 6)),)
        edits.append(batch)
        for node, parent in batch:
            current[node] = parent

    # Each proposed navigation layout assigns three chapters to each guide.
    drafts = []
    for _ in range(16):
        layout = shuffle(list(range(1, 6)) * 3)
        drafts.append(tuple(enumerate(layout, 6)))

    return {"ordinary": ("shuttle", len(initial), initial, tuple(edits)),
            "adverse": ("shuttle", len(initial), initial, tuple(drafts))}


def special(payload):
    """Maintain immediate children and propagate completed edits two levels down."""
    tag, n, initial, batches = payload
    if tag != "shuttle":
        raise ValueError(tag)
    parents = list(initial)
    children = [set() for _ in range(n)]
    for node, parent in enumerate(parents):
        children[parent].add(node)

    view = [(p, parents[p], parents[parents[p]]) for p in parents]
    frames = [tuple(view)]
    for batch in batches:
        changed = set()
        for node, parent in batch:
            old = parents[node]
            if old != parent:
                children[old].remove(node)
                children[parent].add(node)
                parents[node] = parent
                changed.add(node)
        if not changed:
            frames.append(frames[-1])
            continue

        # Only the first three links matter. Siblings share an immutable path.
        for node in changed:
            p = parents[node]
            g = parents[p]
            view[node] = (p, g, parents[g])
            if children[node]:
                path = (node, p, g)
                for child in children[node]:
                    view[child] = path
                    if children[child]:
                        grandchild_path = (child, node, p)
                        for grandchild in children[child]:
                            view[grandchild] = grandchild_path
        frames.append(tuple(view))
    return tuple(frames)
