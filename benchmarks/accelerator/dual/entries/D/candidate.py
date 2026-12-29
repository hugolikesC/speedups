"""Use adjacent intermediate results and promote a recurring value to a table."""


def run(prepare, finish, items):
    if not items:
        return ()

    answers = []
    append = answers.append
    kind = None

    try:
        for item in items:
            key = prepare(item)
            current = type(key)
            if current is not kind:
                answer = finish(key)
                if current is int or current is str or current is bytes:
                    # Switching primitive types starts a separate run.
                    kind = current
                    table = None
                    span = 16
                    last = anchor = key
                    last_answer = anchor_answer = answer
                    refresh = len(answers) + span
                append(answer)
                continue

            if key == last:
                append(last_answer)
                continue

            if table is None:
                if key == anchor:
                    # A return after a different eligible key justifies indexing.
                    answer = anchor_answer
                    table = {anchor: answer, last: last_answer}
                else:
                    answer = finish(key)
                    if len(answers) >= refresh:
                        anchor, anchor_answer = key, answer
                        span = min(4096, span * 2)
                        refresh = len(answers) + span
            elif key in table:
                answer = table[key]
            else:
                answer = finish(key)
                if len(table) < 4096:
                    table[key] = answer
                else:
                    # A fresh region gets a chance to stay unindexed.
                    table = None
                    anchor, anchor_answer = key, answer
                    span = 16
                    refresh = len(answers) + span

            last, last_answer = key, answer
            append(answer)
    except StopIteration as error:
        raise RuntimeError("a mapping callback raised StopIteration") from error

    return tuple(answers)
