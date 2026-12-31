"""Printed fascia stock for a batch of modular grandstands."""

SOURCE = "sum((seats + section) * pitch + 2 * fold for size in range(n) for bank in range(size + 1) for row in range(size + 1) for section in range(bank + row + 1))"


def generate(seed, n):
    return {
        "n": n,
        "seats": 4 + (3 * seed + seed // 11) % 7,
        "pitch": 450 + 10 * (seed % 11),
        "fold": 10 + 5 * ((5 * seed + seed // 77) % 9),
    }


def direct(params):
    n = params["n"]
    seats = params["seats"]
    pitch = params["pitch"]
    fold = params["fold"]
    return sum((seats + section) * pitch + 2 * fold
               for size in range(n)
               for bank in range(size + 1)
               for row in range(size + 1)
               for section in range(bank + row + 1))


def specialist(params):
    n = params["n"]
    # For size s, summing m = bank + row + 1 gives s cubed sections.
    # Summing m*(m-1)/2 gives s*s*(s-1)*(7*s+1)/12 extra seats.
    # Sum these two polynomials over s from 1 through n.
    sections = (n * (n + 1) // 2) ** 2
    extras = (n - 1) * n * (n + 1) * (7 * n * n + 10 * n + 2) // 60
    pitch = params["pitch"]
    return sections * (params["seats"] * pitch + 2 * params["fold"]) + extras * pitch
