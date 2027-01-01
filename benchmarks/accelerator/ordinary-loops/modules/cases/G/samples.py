"""Match the requested top-level definition by line even when names recur
in nested branches, local functions and a multiline example.
"""


def cases():
    revisions = b"""def total(n):
    score = 0
    for i in range(n):
        if i > 0:
            if i % 3 == 0:
                score += i
            else:
                score -= 1
    return score

# Revised scoring rule
def total(n):
    score = 0
    for i in range(n):
        if i % 2:
            if i >= 7:
                score += 2 * i
# The return still belongs to the second definition.
    return score

limit = 7
"""

    conditional = b"""mode = 2
if mode > 0:
    if mode == 2:
        def total(n):
            return n * n
    else:
        def total(n):
            return n + 3

def total(n):
    score = 0
    for i in range(n):
        score += i
    return score
"""

    local = b"""def total(n):
    if n > 0:
        if n < 10:
            def total(k):
                return k * (k + 1) // 2
            return total(n)
    return 0

def total_cost(n):
    return n * 2
"""

    example = b'''def description(n):
    if n:
        if n > 5:
            return """Example calculation
def total(n):
    return n + 1
"""
    return "short"

def total(n):
    result = 0
    for i in range(n):
        if i > 2:
            if i < 8:
                result += i
    return result'''

    return (
        (revisions, 1, "total"),
        (revisions, 12, "total"),
        (revisions, 11, "total"),
        (conditional, 4, "total"),
        (conditional, 7, "total"),
        (conditional, 10, "total"),
        (local, 1, "total"),
        (local, 4, "total"),
        (local, 9, "total"),
        (example, 1, "description"),
        (example, 5, "total"),
        (example, 10, "total"),
    )
