"""Two generated shop workloads with explicit edits and data-dependent reads."""
from random import Random


def _link(slot, read):
    """Resolve a catalog tile to its current product path."""
    sku = read("pin/" + slot)
    if sku is None:
        sku = read("listing/" + slot)
    if type(sku) is not str:
        return None
    category = read("category/" + sku)
    if type(category) is not str:
        return None
    department = read("parent/" + category)
    if type(department) is not str:
        return None
    top = read("segment/" + department)
    section = read("segment/" + category)
    handle = read("handle/" + sku)
    if type(top) is str and type(section) is str and type(handle) is str:
        return f"/{top}/{section}/{handle}"
    return None


def _catalog(rng):
    departments = (
        ("kitchen", "bowls kettles pans scales mugs"),
        ("garden", "pots gloves hoses trellises tubs"),
        ("lighting", "lamps bulbs pendants shades lanterns"),
        ("office", "chairs desks organisers notebooks pens"),
        ("linen", "sheets towels blankets pillows quilts"),
        ("storage", "crates drawers baskets racks hooks"),
        ("decor", "frames vases clocks mirrors rugs"),
        ("outdoors", "benches hammocks tables cushions umbrellas"),
    )
    state, pages, products = {}, [], []
    width = 48
    for d, (name, sections) in enumerate(departments):
        department = f"d{d}"
        state["segment/" + department] = name
        for slug in sections.split():
            category = f"c{len(pages)}"
            pages.append(category)
            state["parent/" + category] = department
            state["segment/" + category] = slug
            for col in range(width):
                sku = f"p{len(products):04d}"
                products.append(sku)
                state[f"listing/{category}/{col}"] = sku
                state["category/" + sku] = category
                state["handle/" + sku] = f"{slug}-{sku}"

    for col, sku in enumerate(rng.sample(products, width)):
        state[f"listing/front/{col}"] = sku

    # Merchandising refreshes the same front page, then visits each section.
    # Both phases issue the same number of requests and the same edit process.
    rng.shuffle(pages)
    frames = []
    previous_pin = restore = None
    for step, page in enumerate(["front"] * len(pages) + pages):
        slots = [f"{page}/{col}" for col in range(width)]
        delta = {}
        if previous_pin is not None:
            delta[previous_pin] = None
        promo = rng.choice(slots[3:])
        previous_pin = "pin/" + promo
        delta[previous_pin] = rng.choice(products)

        # Product moves and link changes continue even off screen.
        for sku in rng.sample(products, 2):
            delta["category/" + sku] = rng.choice(pages)
        for sku in rng.sample(products, 5):
            delta["handle/" + sku] = f"series-{rng.randrange(12)}-{sku}"
        if step % 10 == 4:
            category = page if page != "front" else rng.choice(pages)
            delta["segment/" + category] = state["segment/" + category] + "-collection"

        # A temporarily unpublished product returns with a new URL.
        if restore is not None:
            delta["handle/" + restore] = f"new-{restore}"
            restore = None
        if step % 8 == 2:
            slot = rng.choice(slots)
            restore = state["listing/" + slot]
            delta["handle/" + restore] = None

        # The featured strip also needs links for four cards on the page.
        frames.append((delta, slots + [promo] + slots[:3]))
    return "f-catalog-links", _link, state, frames


def _badge(sku, read):
    """Return a message, pickup count or status, shipping hint, or None."""
    copy = read("badge/" + sku)
    if copy is not None:
        return copy
    store = read("pickup")
    if type(store) is str:
        stock = read(f"stock/{store}/{sku}")
        if stock is not None:
            return stock
    return read("shipping/" + sku)


def _stock(rng):
    """A missing listing, a count in progress, or a published quantity."""
    status = rng.randrange(18)
    if status < 3:
        return None
    if status == 3:
        return "Counting stock"
    return rng.randrange(20)


def _pickup(rng):
    stores = ("coast", "central", "valley")
    messages = ("Online only", "Preorder", "Clearance", "")
    shipping = ("Ships today", "Ships in two days", "Check delivery")
    products = [f"g{i:03d}" for i in range(400)]
    rng.shuffle(products)
    visible, background = products[:80], products[80:]
    state = {"pickup": stores[0]}
    for sku in products:
        for store in stores:
            stock = _stock(rng)
            if stock is not None:
                state[f"stock/{store}/{sku}"] = stock
        if rng.randrange(4):
            state["shipping/" + sku] = rng.choice(shipping)
        if rng.randrange(4) == 0:
            state["badge/" + sku] = rng.choice(messages)

    frames = []
    for step in range(108):
        store = stores[(step // 27) % len(stores)]
        switch = step > 0 and step % 27 == 0
        delta = {"pickup": store} if switch else {}
        for sku in rng.sample(visible, 24):
            delta[f"stock/{store}/{sku}"] = _stock(rng)
        for sku in rng.sample(background, 6):
            delta[f"stock/{rng.choice(stores)}/{sku}"] = rng.randrange(20)
        for sku in rng.sample(visible, 4):
            delta["badge/" + sku] = rng.choice(messages) if rng.randrange(3) == 0 else None
        for sku in rng.sample(visible, 2):
            delta["shipping/" + sku] = rng.choice(shipping) if rng.randrange(4) else None

        # Store changes arrive between renders. The next view includes a
        # four-item comparison bar pointing to already visible products.
        requests = [] if switch else visible + visible[:4]
        frames.append((delta, requests))
    return "f-pickup-badges", _badge, state, frames


def cases(seed):
    """Materialize independent edit streams in a stable order."""
    source = Random(seed)
    yield _catalog(Random(source.getrandbits(64)))
    yield _pickup(Random(source.getrandbits(64)))
