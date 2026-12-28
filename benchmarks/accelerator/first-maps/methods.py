"""General-purpose controls, loaded fresh for each measured invocation."""


def direct(convert, items):
    return tuple(map(convert, items))


def keys(convert, items):
    answers = dict.fromkeys(items)
    for key in answers:
        answers[key] = convert(key)
    return tuple(map(answers.__getitem__, items))
