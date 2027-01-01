"""Count exact status markers in a packaging line's log.

Each second the line records R for running, P for paused or J for jammed.
The answer counts starting seconds of the requested sequence, including
overlaps. For example, RPRPR contains two one-second pauses marked by RPR.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    marker = rng.choice(("RPR", "PRP", "RJR", "RRR", "PPP", "RPRPR"))
    # Running tends to persist. A jam often leads to a pause before restart.
    transitions = {"R": "RRRRRRRPPJ", "P": "RRRPPPP", "J": "JJPPR"}
    state = rng.choice("RRRPJ")
    samples = []
    for _ in range(n):
        samples.append(state)
        state = rng.choice(transitions[state])
    return "".join(samples), marker


def total(log, marker):
    count = 0
    start = 0
    while (hit := log.find(marker, start)) != -1:
        count += 1
        start = hit + 1
    return count


def check(log, marker):
    width = len(marker)
    return sum(log[i:i + width] == marker for i in range(len(log) - width + 1))
