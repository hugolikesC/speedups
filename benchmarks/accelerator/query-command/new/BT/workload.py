"""Scoring distance for an accordion-fold proof catalogue."""

SOURCE = "sum((pattern[2] * pattern[3] + setup[2]) * pattern[1] * strip[0] * setup[1] for pattern in patterns for strip in papers if pattern[0] <= strip[1] for setup in setups if setup[0] == strip[2])"


def direct(data):
    patterns = data["patterns"]
    papers = data["papers"]
    setups = data["setups"]
    return sum((pattern[2] * pattern[3] + setup[2]) * pattern[1] * strip[0] * setup[1] for pattern in patterns for strip in papers if pattern[0] <= strip[1] for setup in setups if setup[0] == strip[2])


def generate(seed, n):
    state = 1 + seed % 2147483646

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % limit

    patterns = []
    papers = []
    setups = []
    grades = (n + 4) // 5
    widths = (50, 65, 75, 90, 105, 120, 150, 180, 210)
    allowances = (0, 0, 5, 10, 20, 30, 50, 100)
    for i in range(n):
        panels = 4 + draw(9)
        pitch = 25 + 5 * draw(10)
        length = panels * pitch
        patterns.append((length, panels - 1, 1 + draw(3), 1 + draw(5)))

        # Order a strip format for this design. It can also serve shorter ones.
        width = widths[draw(len(widths))]
        available = length + allowances[draw(len(allowances))]
        grade = 101 + 3 * (i % grades)
        papers.append((width, available, grade, 10000 + i))

        # Each stock specification has a standard setup. Other settings
        # test alternative tools, numbers of passes and calibration needs.
        recipe = i if i < grades else draw(grades)
        passes = (1, 1, 1, 2, 2, 3)[draw(6)]
        setups.append((101 + 3 * recipe, passes, draw(4), 30000 + i))
    return {"patterns": tuple(patterns), "papers": tuple(papers), "setups": tuple(setups)}
