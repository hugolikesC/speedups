"""Fresh controls, with every reuse table built inside the first invocation."""


def direct(prepare, finish, items):
    return tuple(map(finish, map(prepare, items)))


def keys(prepare, finish, items):
    prepared = tuple(map(prepare, items))
    table = dict.fromkeys(prepared)
    for key in table:
        table[key] = finish(key)
    return tuple(map(table.__getitem__, prepared))


def cache(prepare, finish, items):
    from functools import cache
    return tuple(map(cache(finish), map(prepare, items)))
