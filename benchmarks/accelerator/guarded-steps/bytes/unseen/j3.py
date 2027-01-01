"""Count unescaped field separators, escaped bytes and dangling escapes in a pipe-delimited feed."""


def solve(data, seed):
    pending = 0
    separators = 0
    escaped = 0
    for x in data:
        if pending == 1:
            escaped += 1
            pending = 0
        elif x == 92:
            pending = 1
        elif x == 124:
            separators += 1
    return separators, escaped, pending


def control(data, seed):
    # Cancel pairs of backslashes before testing separator boundaries.
    rest = data.replace(b"\\\\", b"")
    pairs = (len(data) - len(rest)) // 2
    dangling = int(rest.endswith(b"\\"))
    separators = rest.count(b"|") - rest.count(b"\\|")
    escaped = pairs + rest.count(b"\\") - dangling
    return separators, escaped, dangling
