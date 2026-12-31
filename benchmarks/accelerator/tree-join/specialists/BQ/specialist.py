"""Exact solver for the fixed bookshop order and shipment schema."""


def _by_second_key(rows):
    # Both contributor credits and shipment postings join on k2.
    totals = {}
    get = totals.get
    for weight, _, key, _ in rows:
        count, points = get(key, (0, 0))
        totals[key] = count + 1, points + weight
    return totals


def _edition_totals(editions, credits):
    title_get = _by_second_key(credits).get
    result = {}
    for weight, title, _, edition in editions:
        pair = title_get(title)
        # Even unmatched rows occupy a key so the size test proves uniqueness.
        result[edition] = None if pair is None else (pair[0], weight * pair[1])
    if len(result) == len(editions):
        return result

    # Duplicate edition keys can identify different titles.
    result.clear()
    get = result.get
    for weight, title, _, edition in editions:
        pair = title_get(title)
        if pair is not None:
            count, points = get(edition, (0, 0))
            result[edition] = count + pair[0], points + weight * pair[1]
    return result


def _order_totals(lines, editions):
    edition_get = editions.get
    totals = {}
    get = totals.get
    previous = None
    count = points = 0
    for copies, order, edition, _ in lines:
        pair = edition_get(edition)
        if pair is None:
            continue
        if order != previous:
            if previous is not None:
                totals[previous] = count, points
            # Resume any earlier run of this order, even in shuffled input.
            count, points = get(order, (0, 0))
            previous = order
        count += pair[0]
        points += copies * pair[1]
    if previous is not None:
        totals[previous] = count, points
    return totals


def solve(tables, edges, group):
    """Return (shop, count, points) in ascending shop order for schema CO."""
    if not all(tables):
        return ()
    orders, lines, editions, credits, postings = tables
    sales = _order_totals(lines, _edition_totals(editions, credits))
    if not sales:
        return ()
    order_get = sales.get
    batch_get = _by_second_key(postings).get
    shops = {}
    shop_get = shops.get
    for direction, order, batch, shop in orders:
        sale = order_get(order)
        if sale is None:
            continue
        posting = batch_get(batch)
        if posting is None:
            continue
        count, points = shop_get(shop, (0, 0))
        shops[shop] = (
            count + sale[0] * posting[0],
            points + direction * sale[1] * posting[1],
        )
    return tuple((shop, *shops[shop]) for shop in sorted(shops))
