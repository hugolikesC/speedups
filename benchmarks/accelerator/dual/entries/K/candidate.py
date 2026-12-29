"""Reuse completed positions in a two-stage batch, with separate typed indexes."""


def _page(pages, kind):
    # An arbitrary metaclass can override both hashing and equality.
    if kind is not int and kind is not str and kind is not bytes:
        return None
    page = pages.get(kind)
    if page is None:
        pages[kind] = page = {}
    return page


def run(prepare, finish, items):
    try:
        if len(items) < 2:
            return (finish(prepare(items[0])),) if items else ()

        raw_pages, prepared_pages = {}, {}
        raw_type = prepared_type = raw = prepared = None
        raw_limit = 128
        prepared_limit = 1024
        resume, last_hit = 0, -1
        results = []
        append = results.append

        for i, item in enumerate(items):
            if i >= resume:
                kind = type(item)
                if kind is not raw_type:
                    raw_type = kind
                    raw = _page(raw_pages, kind)
                if raw is not None:
                    # A new index is always larger than every recorded index.
                    earlier = raw.setdefault(item, i)
                    if earlier != i:
                        last_hit = i
                        append(results[earlier])
                        continue
                    if len(raw) > raw_limit:
                        raw.clear()
                        raw[item] = i
                        # On a cold stretch, suspend only raw lookups.
                        if i - last_hit >= raw_limit:
                            resume = i + 1 + 4 * raw_limit

            value = prepare(item)
            kind = type(value)
            if kind is not prepared_type:
                prepared_type = kind
                prepared = _page(prepared_pages, kind)
            if prepared is not None:
                earlier = prepared.setdefault(value, i)
                if earlier != i:
                    append(results[earlier])
                    del value
                    continue
                if len(prepared) > prepared_limit:
                    prepared.clear()
                    prepared[value] = i
            append(finish(value))
            # A run of raw hits should not keep a temporary object alive.
            del value
        return tuple(results)
    except StopIteration as error:
        raise RuntimeError("batch callback raised StopIteration") from error
