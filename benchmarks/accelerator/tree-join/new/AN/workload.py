"""Generate a subject index linking dictionary spellings to usage examples."""

from collections import Counter
from itertools import count
from random import Random


def _senses(rng):
    # Most words have a single meaning. Further senses often stay in the
    # same subject, but a word may also be used in an unrelated field.
    subjects = (1, 1, 1, 1, 2, 2, 2, 3, 3, 4, 5, 6, 7, 8, 9)
    for word in count(1):
        primary = rng.choice(subjects)
        variants = rng.choice((0, 0, 0, 1, 1, 2))
        meanings = rng.choice((1, 1, 1, 1, 2, 2, 3, 4))
        for rank in range(1, meanings + 1):
            area = primary if rank == 1 or rng.randrange(3) else rng.choice(subjects)
            topic = rng.randrange(1, 6)
            core = area * 10 + topic
            related = area * 10 + topic % 5 + 1
            broad = area * 10
            yield word, rank, variants, core, related, broad


def generate(seed, n):
    """Build an index from exactly n annotated quotations."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected an integer n from 1 through 8192")
    rng = Random(seed)
    domains = set()
    links = []
    meanings = []
    spellings = {}
    quotes = []

    for sense, entry in enumerate(_senses(rng), 1):
        word, rank, variants, core, related, broad = entry
        meanings.append((1, sense, word, rank))
        support = Counter()
        examples = min(n - len(quotes), rng.choice((1, 1, 2, 2, 3, 4, 6, 8)))
        for i in range(examples):
            domain = core if not i else rng.choice((core, core, core, related, broad))
            support[domain] += 1
            # The first quotation uses the headword spelling.
            variant = 0
            if i and variants and rng.randrange(3) == 0:
                variant = rng.randrange(1, variants + 1)
            spellings.setdefault((word, variant), len(spellings) + 1)
            verdict = rng.choice((-2, -1, 0, 1, 1, 1, 2, 2))
            source = rng.randrange(1, 33)
            quotes.append((verdict, source, sense, len(quotes) + 1))

        for domain, frequency in support.items():
            domains.add(domain)
            links.append((min(2, frequency), domain, frequency, sense))
        if len(quotes) == n:
            break

    catalog = tuple(
        (rng.choice((1, 1, 1, 2)), domain // 10, domain, domain % 10)
        for domain in sorted(domains)
    )
    forms = tuple(
        (2 if variant == 0 else 1, spelling, variant, word)
        for (word, variant), spelling in spellings.items()
    )
    tables = (catalog, tuple(links), tuple(meanings), forms, tuple(quotes))
    edges = ((0, 2, 1), (1, 3, 1), (2, 2, 3), (2, 1, 2))
    return tables, edges, 1
