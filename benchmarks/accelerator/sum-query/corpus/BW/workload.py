"""Measure differences in heading density across direct directories."""

SOURCE = "sum((doc[2]*peer[3] - doc[3]*peer[2]) * (doc[2]*peer[3] - doc[3]*peer[2]) for doc in sections for peer in sections2 if doc[1] != peer[1])"


def direct(data):
    sections = data["sections"]
    sections2 = data["sections2"]
    return sum(
        (doc[2] * peer[3] - doc[3] * peer[2])
        * (doc[2] * peer[3] - doc[3] * peer[2])
        for doc in sections
        for peer in sections2
        if doc[1] != peer[1]
    )


def specialist(data):
    small = data["sections"]
    large = data["sections2"]
    if not small or not large:
        return 0
    # Exchanging the inputs negates the difference before it is squared.
    if len(small) > len(large):
        small, large = large, small

    by_folder = {}
    lookup = by_folder.get
    total_hh = total_hl = total_ll = 0
    for _, folder, h, lines in small:
        hh = h * h
        hl = h * lines
        ll = lines * lines
        total_hh += hh
        total_hl += hl
        total_ll += ll
        sums = lookup(folder)
        if sums is None:
            by_folder[folder] = [hh, hl, ll]
        else:
            sums[0] += hh
            sums[1] += hl
            sums[2] += ll

    if small == large:
        # On identical tables both square terms give the same total.
        result = total_hh * total_ll - total_hl * total_hl
        for hh, hl, ll in by_folder.values():
            result -= hh * ll - hl * hl
        return 2 * result

    result = 0
    for _, folder, h, lines in large:
        hh, hl, ll = lookup(folder, (0, 0, 0))
        result += ((total_hh - hh) * lines * lines
                   + (total_ll - ll) * h * h
                   - 2 * (total_hl - hl) * h * lines)
    return result
