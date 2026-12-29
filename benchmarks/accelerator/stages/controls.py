"""A new, caller-local dictionary of complete prepared values."""


def keys(prepare, finish, items):
    values = tuple(map(prepare, items))
    table = dict.fromkeys(values)
    for key in table:
        table[key] = finish(key)
    return tuple(map(table.__getitem__, values))
