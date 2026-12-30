import json
import random


TITLE = "First Markdown diagnostic by file and line"
DESCRIPTION = "Shuffled editor diagnostics sort by file name and then by the line in each JSON report, keeping arrival order on the same line."


def make(n, seed):
    rng = random.Random(seed)
    files = n - n // 16
    messages = ("Broken reference", "Empty heading", "Unclosed code span", "Trailing spaces")
    rows = []
    for i in range(n):
        index = i if i < files else rng.randrange(files)
        name = f"chapter-{index // 64 + 1:03d}/topic-{index % 64 + 1:02d}.md"
        report = json.dumps({
            "line": rng.randint(1, 400),
            "column": rng.randint(1, 80),
            "message": rng.choice(messages),
        })
        rows.append((name, report))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return json.loads(row[1])["line"]


def limit(n):
    return 1
