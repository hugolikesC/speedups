"""Check the contents of printable arithmetic workbooks against an editor's index.

Each round covers four topics. The first heading keeps its name and later copies
get numbered suffixes. The index mixes published headings and exercises with
headings from a planned extension and missing-operand versions of the same
exercises. The printed edition leaves only the answer blank.
"""

from random import Random


_TOPICS = (
    ("Addition within 100", "+"),
    ("Subtraction within 100", "−"),
    ("Multiplication tables", "×"),
    ("Exact division", "÷"),
)


def _exercise(rng, symbol):
    if symbol in ("+", "−"):
        x = rng.randint(12, 79)
        y = rng.randint(4, 100 - x)
        result = x + y
    else:
        x, y = rng.randint(2, 12), rng.randint(2, 12)
        result = x * y
    if symbol in ("−", "÷"):
        x, result = result, x
    return f"{x} {symbol} {y} = ____", f"{x} {symbol} ____ = {result}"


def generate(seed, count, length, terms):
    rng = Random(seed)
    # Varying the number of index entries leaves the printed sheets intact.
    drills = Random(rng.getrandbits(64))
    title_count = (terms + 1) // 2
    current = min(count, (title_count + 1) // 2)
    planned = title_count - current
    sections = []
    for start in range(0, count + planned, len(_TOPICS)):
        suffix = f" ({start // len(_TOPICS) + 1})" if start else ""
        for name, symbol in rng.sample(_TOPICS, len(_TOPICS)):
            sections.append((name + suffix, symbol))

    files = []
    exercises = {}
    for page, (title, symbol) in enumerate(sections[:count], 1):
        heading = f"{title}\nFill in the blanks.\n\n".encode()
        footer = f"\nPractice workbook  |  Sheet {page}\n".encode()
        # Each cell has one operator, whose UTF-8 width depends on the topic.
        cell_bytes = len(symbol.ljust(20).encode())
        columns = 3
        if length < len(heading) + len(footer) + columns * cell_bytes + 1:
            heading, footer, columns = f"{title}\n".encode(), b"", 1
        rows = (length - len(heading) - len(footer)) // (columns * cell_bytes + 1)
        body = bytearray(heading)
        for _ in range(rows):
            for _ in range(columns):
                printed, draft = _exercise(drills, symbol)
                exercises[printed] = draft
                body.extend(printed.ljust(20).encode())
            body.extend(b"\n")
        files.append(bytes(body).ljust(length - len(footer)) + footer)

    names = [title for title, _ in sections]
    queries = rng.sample(names[:count], current) + names[count:count + planned]
    # Pair each selected exercise with its earlier wording.
    pairs = list(exercises.items())
    rng.shuffle(pairs)
    for i in range(terms - title_count):
        queries.append(pairs[(i // 2) % len(pairs)][i % 2])
    rng.shuffle(queries)
    return tuple(files), tuple(query.encode() for query in queries)
