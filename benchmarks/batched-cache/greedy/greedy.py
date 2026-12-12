"""Pack a finite stream of request lists into longest legal groups."""


def pack(batches, max_requests):
    """Yield (exclusive row stop, merged list), in order, never splitting a row.

    A nonfitting row has already been read when its predecessor group is
    yielded. This operation changes the producer's delivery schedule.
    """
    if type(max_requests) is not int or max_requests < 1:
        raise ValueError("max_requests must be a positive plain integer")
    group = []
    stop = 0
    for stop, row in enumerate(batches, 1):
        if type(row) is not list or any(type(x) is not str for x in row):
            raise TypeError("expected plain lists of plain strings")
        if len(row) > max_requests:
            raise ValueError("an original row exceeds the group limit")
        if len(group) + len(row) > max_requests:
            old, group = group, row.copy()
            del row
            yield stop - 1, old
            del old
        else:
            group.extend(row)
            del row
    if stop:
        yield stop, group
