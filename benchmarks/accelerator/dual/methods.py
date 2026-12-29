"""The valid applications supply total, pure callbacks with plain scalar values."""


def direct(prepare, finish, items):
    return tuple(map(finish, map(prepare, items)))


def keys(prepare, finish, items):
    middle = tuple(map(prepare, items))
    table = dict.fromkeys(middle)
    for value in table:
        table[value] = finish(value)
    return tuple(map(table.__getitem__, middle))
