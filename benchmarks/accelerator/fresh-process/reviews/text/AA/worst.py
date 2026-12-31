"""Count check-ins for each station in one shared log interval."""


def example(n):
    """Generate n fixed-width check-ins, allowing a partial polling round."""
    if type(n) is not int or not 1 <= n <= 4096:
        raise ValueError("n must be an integer from 1 through 4096")
    stations = (n + 3) // 4
    records = tuple(f"ID{i:05d}\n".encode("ascii") for i in range(stations))
    data = (b"".join(records) * 4)[:8 * n]
    requests = tuple((0, len(data), record) for record in records)
    return data, requests
