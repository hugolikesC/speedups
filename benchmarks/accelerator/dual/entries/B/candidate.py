"""Order-preserving reuse for two deterministic stages."""


def run(prepare, finish, items):
    if not items:
        return ()
    try:
        if len(items) == 1:
            return (finish(prepare(items[0])),)

        stream = iter(items)
        answers = []
        missing = object()
        inputs = {}
        raw_type = mid_type = None
        raw_hit = mid_hit = False
        review = 64
        history = None
        distant_hit = False
        limit = 64

        for item in stream:
            # Each table admits one exact type, chosen by its first eligible key.
            if inputs is not None:
                token = type(item)
                if token is raw_type:
                    answer = inputs.get(item, missing)
                    if answer is not missing:
                        raw_hit = True
                        answers.append(answer)
                        continue
                elif raw_type is None and (token is int or token is str or token is bytes):
                    raw_type = token

            value = prepare(item)
            kind = type(value)
            if kind is not mid_type:
                answer = finish(value)
                if mid_type is None and (kind is int or kind is str or kind is bytes):
                    mid_type = kind
                    last, previous = value, answer
                del value
            elif value == last:
                # Consecutive matches need no hashing or history allocation.
                mid_hit = True
                answer = previous
            else:
                if history is None:
                    history = {last: previous}
                answer = history.get(value, missing)
                if answer is missing:
                    answer = finish(value)
                    # Grow only after a hit outside the last-value register.
                    if len(history) == limit:
                        if distant_hit and limit < 4096:
                            limit *= 2
                        else:
                            history.clear()
                            limit = 64
                        distant_hit = False
                    history[value] = answer
                else:
                    mid_hit = distant_hit = True
                last, previous = value, answer

            answers.append(answer)
            if inputs is not None:
                if token is raw_type:
                    if len(inputs) == 4096:
                        inputs.clear()
                    inputs[item] = answer

                # Only inspect the window on a raw miss. Hits can defer review.
                if len(answers) >= review:
                    if raw_hit:
                        raw_hit = mid_hit = False
                        review = len(answers) + min(len(answers), 4096)
                    else:
                        inputs = None
                        if not mid_hit:
                            history = last = value = None
                            for rest in stream:
                                answers.append(finish(prepare(rest)))
                            break

        return tuple(answers)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
