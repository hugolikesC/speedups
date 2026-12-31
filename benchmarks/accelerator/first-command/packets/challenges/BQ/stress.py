"""Complete request and reply streams at the batch count boundary."""

import json


def _lines(records, ending=b"\n", final=True):
    payload = ending.join(json.dumps(row, separators=(",", ":")).encode("ascii")
                          for row in records)
    return payload + ending if final else payload


def _mixed():
    jobs, answers = [], []
    for tag in range(32):
        rows = ((tag, 3, -7, 2), (-2, tag, 0, 1))
        jobs.append(("sum", "sum(row[0]*row[1] + row[2] - row[3] for row in parts)",
                     {"parts": rows}))
        answers.append(tag - 10)

        jobs.append(("ranges", "sum(j + 1 for i in range(n) for j in range(i + 1))",
                     {"n": tag}))
        answers.append(tag * (tag + 1) * (tag + 2) // 6)

        steps = tag % 7
        matrix = ((1, 0, 2), (1, 1, -1))
        jobs.append(("step", "", ((tag, -tag), (matrix,), steps)))
        answers.append((tag + 2 * steps, -tag + steps * (tag + steps - 2)))

        length = tag % 9
        queries = ((0, length), (1, 0), (0, length), (1, length + 1))
        costs = (tag + 1, -tag - 2)
        jobs.append(("walk", "", ((1, 0), costs, queries)))
        # A full pair of departures costs minus one from either start.
        answers.append(tuple(((start + ticks) % 2,
                              -(ticks // 2) + (costs[start] if ticks % 2 else 0))
                             for start, ticks in queries))
    return jobs, answers


def cases():
    jobs, answers = _mixed()
    crlf = b"\r\n"
    sizes = (*range(126), 10**15)
    odds = [("ranges", "sum(2*i + 1 for i in range(n))", {"n": n}) for n in sizes]
    empty = ("walk", "", ((0,), (-1000000,), ()))
    final = ("walk", "", ((0,), (-1000000,), ((0, 10**15), (0, 0), (0, 10**15))))
    repeats = [empty] * 127 + [final]
    replies = [()] * 127 + [((0, -10**21), (0, 0), (0, -10**21))]
    negative = ("step", "", ((0,), (((1, 0),),), -1))
    ragged = ("step", "", ((4, 7), (((1, 0, 1), (0, 1)),), 3))
    return (
        ("limitlf", _lines(jobs), _lines(answers)),
        ("reversecrlf", _lines(jobs[::-1], crlf, False), _lines(answers[::-1])),
        ("belowlimit", _lines(odds, crlf), _lines(n * n for n in sizes)),
        ("emptywalks", _lines(repeats, final=False), _lines(replies)),
        ("extraline", _lines(jobs + [empty], final=False), None),
        ("overrepeat", _lines([empty] * 129, crlf), None),
        ("negativeend", _lines(jobs[:-1] + [negative]), None),
        ("raggedend", _lines(odds + [ragged], crlf, False), None),
    )
