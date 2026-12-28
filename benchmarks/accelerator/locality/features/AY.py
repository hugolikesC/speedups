"""True means most sampled draft pairs retain a matching prefix or suffix
of up to 64 pots. False means weaker evidence of reusable sections.
A fixed border can hide a complete redesign of the interior.
"""


def group(payload):
    drafts = payload[1]
    n = len(drafts)
    pairs = (1, n // 2, n - 1) if n >= 4 else range(1, n)
    matches = 0
    for i in pairs:
        old, new = drafts[i - 1], drafts[i]
        if old[:64] == new[:64] or old[-64:] == new[-64:]:
            matches += 1
    return 2 * matches > len(pairs)
