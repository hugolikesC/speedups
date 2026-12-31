"""Wet paint needed for qualifying furniture finish sample runs."""

SOURCE = "sum(front[2] * front[3] * shade[2] + shade[3] for front in fronts for shade in shades if shade[1] >= front[1])"


def direct(data):
    fronts = data["fronts"]
    shades = data["shades"]
    return sum(front[2] * front[3] * shade[2] + shade[3]
               for front in fronts for shade in shades if shade[1] >= front[1])


def generate(seed, n):
    """Pair light and dark substrates, and standard and high-opacity mixes."""
    state = seed % 2147483646 + 1

    def pick(options):
        nonlocal state
        state = state * 48271 % 2147483647
        return options[state % len(options)]

    fronts = []
    shades = []
    for i in range(n):
        if i % 2 == 0:
            area = pick((50, 75, 100, 100, 150, 200, 300))
            copies = pick((2, 3, 3, 4, 5))
            required = pick((92, 94, 94, 96, 96, 96))
            opacity = pick((91, 93, 94, 95, 96, 96, 97))
            rate = pick((9, 10, 11, 12, 13))
        else:
            required = pick((98, 98, 99))
            opacity = pick((98, 98, 99, 99))
            rate = pick((12, 13, 14, 15, 16, 17))
        residue = pick((300, 450, 600, 750, 900))
        fronts.append((i + 1, required, area, copies))
        shades.append((i + 1, opacity, rate, residue))
    return {"fronts": tuple(fronts), "shades": tuple(shades)}
