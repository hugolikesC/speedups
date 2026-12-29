"""Build a target path and ordered heading index for each resolved local link."""
from functools import cache
import posixpath
import re

# Prefixing a newline gives the first line the same grammar as every later line.
MARKER = re.compile(r"\n {0,3}(#{1,6}(?=[ \t\n]|\Z)|`{3,}|~{3,})([^\n]*)")


def target(event):
    source, _, literal = event
    path = literal.partition("#")[0]
    if not path:
        return source
    if path.endswith("/"):
        path += "README.md"
    return posixpath.normpath(posixpath.join(posixpath.dirname(source), path))


def headings(text):
    rows = []
    fence = ""
    for mark, rest in MARKER.findall("\n"+text):
        if fence:
            if mark.startswith(fence) and not rest.strip(" \t"):
                fence = ""
        elif mark[0] != "#":
            fence = mark
        else:
            title = rest.strip(" \t")
            if title.endswith("#"):
                bare = title.rstrip("#")
                if not bare or bare[-1] in " \t":
                    title = bare.rstrip(" \t")
            rows.append((len(mark), title))
    return tuple(rows)


def dictionary(events, finish):
    values, replies = {}, []
    for event in events:
        name = target(event)
        if name not in values:
            values[name] = finish(name)
        replies.append(values[name])
    return tuple(replies)


def indexed(events, pages):
    """Exploit adjacent sources and reuse literal destinations within one source."""
    values, replies = {}, []
    previous = None
    for source, _, literal in events:
        if source != previous:
            previous = source
            prefix = source.rpartition("/")[0]
            prefix += "/" if prefix else ""
            local = {}
        reply = local.get(literal)
        if reply is None:
            path = literal.partition("#")[0]
            if not path:
                name = source
            elif "/" not in path:
                name = prefix + path
            else:
                if path.endswith("/"):
                    path += "README.md"
                name = posixpath.normpath(prefix + path)
            reply = values.get(name)
            if reply is None:
                reply = values[name] = name, headings(pages[name])
            local[literal] = reply
        replies.append(reply)
    return tuple(replies)


def run(method, events, pages):
    def finish(name):
        return name, headings(pages[name])

    if method == "Direct":
        return tuple(map(finish, map(target, events)))
    if method == "Dictionary":
        return dictionary(events, finish)
    if method == "Cache":
        return tuple(map(cache(finish), map(target, events)))
    if method == "Indexed":
        return indexed(events, pages)
    if method == "Portable":
        from speedups.first import map_stages
        return map_stages(target, finish, events)
    if method == "Bundled":
        from speedups.first import map_stages_bundled
        return map_stages_bundled(target, finish, events)
    raise ValueError("invalid method")
