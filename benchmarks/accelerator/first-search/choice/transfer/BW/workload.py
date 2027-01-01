"""Find references to revised symbolic constants in algebra exercise scripts.

Each worksheet draws on assigned coefficient pairs and a few review sets
shared with other worksheets. Its generator yields prompts for a symbolic
variable x. The revision list names one coefficient per selected set and
includes retired sets from an older edition that no worksheet uses.
"""

from random import Random


_FORMS = (
    ("SLOPE", "INTERCEPT", '"solve", {0} * x + {1}, {2}'),
    ("STRETCH", "SHIFT", '"expand", {0} * ({2} * x + {1}) ** 2'),
    ("CENTER", "HEIGHT", '"evaluate", (x - {0}) ** 2 + {1}, {2}'),
    ("RATE", "FEE", '"solve", {0} * (x + {2}), {1}'),
    ("WIDTH", "DEPTH", '"expand", (x + {0}) * ({2} * x + {1})'),
    ("GAIN", "LOSS", '"simplify", {0} * (x + {2}) - {1} * x'),
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    active = max(count, terms)
    retired = max(2, terms // 4)
    sets = []
    for code in rng.sample(range(10000), active + retired):
        left, right, form = rng.choice(_FORMS)
        suffix = f"_{code:04d}"
        sets.append((left + suffix, right + suffix, form))

    current = sets[:active]
    changes = rng.sample(current, terms - retired) + sets[active:]
    words = [rng.choice(pair[:2]).encode("ascii") for pair in changes]
    rng.shuffle(words)

    files = []
    for index in range(count):
        assigned = current[index::count]
        review = rng.sample(current, min(active, max(2, length // 512)))
        pool = assigned + review
        body = bytearray(f"def worksheet_{index + 1:03d}(x):\n", "ascii")
        # Vary the numeric exercise data on each pass through the pool.
        while len(body) < length:
            rng.shuffle(pool)
            for left, right, form in pool:
                prompt = form.format(left, right, rng.randrange(1, 100))
                line = f"    yield {prompt}\n".encode("ascii")
                if len(body) + len(line) > length:
                    body.extend(b" " * (length - len(body)))
                    break
                body.extend(line)
        files.append(bytes(body))
    return tuple(files), tuple(words)
