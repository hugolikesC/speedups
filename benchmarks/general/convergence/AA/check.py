"""Verify the scoreboard by chronological table replay."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    results = []
    for state, shots in histories:
        for code in shots:
            state = table[code][state]
        results.append(state)
    return tuple(results)


def compare(label, table, histories):
    expected = replay(table, histories)
    answers = special(label, table, histories)
    assert type(answers) is tuple and all(type(v) is int for v in answers)
    assert answers == expected
    return answers


def main():
    jobs = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1 and batch == cases(seed)
        label, = batch
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
        assert all(c.isalpha() or c in " -" for c in label)
        table, histories = batch[label]
        assert type(table) is tuple and len(table) == 4
        for row in table:
            assert type(row) is bytes and len(row) == 225
            assert max(row) < 225 and len(set(row)) > 1
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            state, shots = pair
            assert type(state) is int and 0 <= state < 225
            assert type(shots) is bytes and len(shots) <= 65536 and max(shots, default=0) < 4
        total = sum(len(s) for _, s in histories)
        assert 32768 <= total <= 262144
        jobs.append((label, table, histories, compare(label, table, histories)))
        print("seed", seed, len(histories), "histories,", total, "events")

    assert jobs[0][:2] == jobs[1][:2] and jobs[0][2] != jobs[1][2]
    assert compare(label, table, ()) == ()
    empty = tuple((s, b"") for s in range(225))
    assert compare(label, table, empty) == tuple(range(225))
    singles = tuple((s, bytes([e])) for s in range(225) for e in range(4))
    compare(label, table, singles)
    words = tuple((s, bytes(word)) for n in (2, 3, 4)
                  for word in product(range(4), repeat=n)
                  for s in (0, 14, 97, 112, 127, 210, 224))
    compare(label, table, words)

    # Omitting three-point attempts must preserve every initial three-point digit.
    made_twos = tuple((s, bytes([1]) * 8) for s in range(225))
    assert compare(label, table, made_twos) == tuple(15 * (s // 15) + 14 for s in range(225))
    both = tuple((s, bytes([1, 2]) * 7) for s in range(225))
    assert compare(label, table, both) == (14,) * 225
    rare = bytes([0]) + bytes([3]) * 65534 + bytes([1])
    assert compare(label, table, ((0, rare), (224, rare), (0, rare))) == (218,) * 3
    for _, saved_table, histories, answers in jobs:
        assert answers == replay(saved_table, histories)
    print("All single transitions, short words, boundary cases and saved answers passed")


if __name__ == "__main__":
    main()
