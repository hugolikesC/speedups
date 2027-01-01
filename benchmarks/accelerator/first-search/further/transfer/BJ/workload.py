"""Fixed-size pages from a Catalan opening practice export.

Different move orders reach one position with a choice of plans. Search
for individual moves, played sequences and annotated variations. Misses
use the same moves in sequences with a withheld third move pair.
"""

from random import Random


_PLANS = (
    ("Ne5", "Nbd7 9. Bf4 c5", "Can the knight stay on e5?"),
    ("cxd5", "exd5 9. Ne5 c5", "Which file opens?"),
    ("Qc2", "Nbd7 9. Rd1 c5", "Compare the central files."),
    ("b3", "c5 9. Bb2 Nbd7", "Trace both long diagonals."),
    ("Bf4", "Nbd7 9. Rc1 c5", "Count the attackers on c5."),
    ("Bg5", "Nbd7 9. cxd5 exd5", "Review the pawn structure."),
)


def _orders(moves):
    # The first pawn move in each list clears the bishop's destination.
    orders = [()]
    for move in moves:
        orders = [p[:i] + (move,) + p[i:] for p in orders for i in range(len(p) + 1)]
    return [p for p in orders if p.index(moves[0]) < p.index(moves[1])]


def _fragments(lines):
    # Each window contains move three. Four pairs determine the fifth,
    # so even one four-move window per line supplies distinct queries.
    spans = ((2, 3), (1, 3), (2, 4), (1, 4), (0, 4), (1, 5))
    return list(dict.fromkeys(" ".join(line[i:j]) for line in lines for i, j in spans))


def generate(seed, count, length, terms):
    rng = Random(seed)
    white = ("g3", "Bg2", "Nf3", "c4", "d4")
    black = ("e6", "Be7", "Nf6", "d5", "b6")
    held = rng.sample([(a, b) for a in white for b in black], 8)
    games, reserve = [], []
    black_orders = _orders(black)
    for w in _orders(white):
        for b in black_orders:
            line = tuple(f"{i}. {wm} {bm}" for i, (wm, bm) in enumerate(zip(w, b), 1))
            target = reserve if (w[2], b[2]) in held else games
            target.append(line)
    rng.shuffle(games)
    files, played, variations = [], {}, {}
    cursor = 0
    for sheet in range(1, count + 1):
        page = bytearray()
        for game in range(1, length // 100 + 2):
            line = games[cursor % len(games)]
            cursor += 1
            (move, reply, note), (other, answer, _) = rng.sample(_PLANS, 2)
            branch = f"(8. {other} {answer})"
            header = f'[Event "Catalan practice"]\n[Round "{sheet}.{game}"]\n[Result "*"]\n\n'
            page.extend((header + " ".join(line)).encode("ascii"))
            if len(page) > length:
                break
            played[line] = None
            tail = f" 6. O-O O-O 7. Nc3 Bb7 8. {move} {branch} 8... {reply} {{{note}}} *\n\n"
            page.extend(tail.encode("ascii"))
            if len(page) > length:
                break
            variations[f"8. {move} {branch}"] = None
        files.append(bytes(page[:length]))

    queries = rng.sample(white + black, min(10, terms // 16))
    queries += rng.sample(list(variations), min(len(variations), terms // 8))
    fragments = _fragments(played)
    missing = max(2, terms // 3, terms - len(queries) - len(fragments))
    queries += rng.sample(fragments, terms - missing - len(queries))
    queries += rng.sample(_fragments(reserve), missing)
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
