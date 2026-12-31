"""Price a locker held throughout one operating session."""

SOURCE = "sum(0 if free_a*x*x + free_b*x + free_c < 0 else rate + (busy_add if busy_a*x*x + busy_b*x + busy_c >= 0 else 0) + (peak_add if peak_a*x*x + peak_b*x + peak_c > 0 else 0) for x in range(n))"


def generate(seed, n):
    span = n - 1
    scale = max(1, span * span // 4)
    busy_percent = 50 + 5 * (seed % 4)
    peak_percent = 80 + 5 * ((seed // 4) % 3)
    return {
        "n": n,
        "free_a": 0,
        "free_b": 1,
        "free_c": -(1 + seed % 2),
        "busy_a": -1,
        "busy_b": span,
        "busy_c": -((busy_percent * scale + 99) // 100),
        "peak_a": -1,
        "peak_b": span,
        "peak_c": -(peak_percent * scale // 100),
        "rate": 10 + 5 * (seed % 3),
        "busy_add": 3 + seed % 5,
        "peak_add": 5 + seed % 7,
    }


def direct(params):
    n = params["n"]
    free_a = params["free_a"]
    free_b = params["free_b"]
    free_c = params["free_c"]
    busy_a = params["busy_a"]
    busy_b = params["busy_b"]
    busy_c = params["busy_c"]
    peak_a = params["peak_a"]
    peak_b = params["peak_b"]
    peak_c = params["peak_c"]
    rate = params["rate"]
    busy_add = params["busy_add"]
    peak_add = params["peak_add"]
    return sum(0 if free_a*x*x + free_b*x + free_c < 0
               else rate + (busy_add if busy_a*x*x + busy_b*x + busy_c >= 0 else 0)
               + (peak_add if peak_a*x*x + peak_b*x + peak_c > 0 else 0)
               for x in range(n))
