"""Build a multilingual site's navigation review workload."""

from random import Random


def generate(seed, n):
    """Return the tables, child edges and grouping column for one release."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    page_count = n - n // 5
    category_count = max(1, page_count // 12)
    bundle_count = max(1, min(2 * category_count, n // 5))
    menu_count = max(1, min((category_count + 5) // 6 + 1, n // 3))
    language_count = max(1, min(12, n // 3))

    # Each category has a core bundle and usually a specialist bundle.
    # A few prominent categories draw extra pages.
    pages = []
    for page in range(page_count):
        if page < category_count:
            category = page
        elif rng.randrange(4) == 0:
            category = rng.randrange(max(1, category_count // 8))
        else:
            category = rng.randrange(category_count)
        specialist = int(rng.randrange(4) == 0)
        bundle = (2 * category + specialist) % bundle_count
        delta = rng.choice((-2, -1, -1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2))
        pages.append((delta, page, bundle, category))

    # A local menu, optional site shortcuts and occasional related menus.
    placements = []
    for category in range(category_count):
        local = category // 6
        placements.append((1, category, 0, local))
        if menu_count > 1 and rng.randrange(3) == 0:
            placements.append((1, category, 1, menu_count - 1))
        if menu_count > 2 and rng.randrange(7) == 0:
            other = (local + rng.randrange(1, menu_count - 1)) % (menu_count - 1)
            placements.append((1, category, 2, other))

    # Every bundle has the default language. Some translations are previews.
    translations = []
    for bundle in range(bundle_count):
        extras = min(language_count - 1, rng.choice((0, 1, 1, 2, 2, 3, 4)))
        languages = [0] + rng.sample(range(1, language_count), extras)
        for language in languages:
            published = 0 if language and rng.randrange(8) == 0 else 1
            translations.append((published, language, bundle, len(translations)))

    # Each page has a canonical route and may also have an alias.
    routes = [(1, 0, page, page) for page in range(page_count)]
    for page in rng.sample(range(page_count), n - page_count):
        routes.append((1, 1, len(routes), page))

    layouts = []
    for menu in range(menu_count):
        widths = min(n, rng.choice((2, 2, 2, 3)))
        starts = (0, 768) if widths == 2 else (0, 600, 1024)
        for device, width in enumerate(starts[:widths]):
            layouts.append((1, width, menu, device))

    # The last nondefault language is being prepared for a future market.
    markets = []
    for language in range(max(1, language_count - 1)):
        for rank in range(min(n, rng.choice((1, 1, 2, 2, 3)))):
            markets.append((1, language, len(markets), rank))

    tables = tuple(map(tuple, (pages, placements, translations, routes, layouts, markets)))
    edges = (
        (0, 3, 1),  # Page category to menu placement
        (0, 2, 2),  # Page bundle to translation
        (0, 1, 3),  # Page identifier to route
        (1, 3, 2),  # Menu to screen layout
        (2, 1, 1),  # Language to target market
    )
    return tables, edges, 3
