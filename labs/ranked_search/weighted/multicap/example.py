"""Plan a lookup in four compressed archive shards with two service limits."""

from fractions import Fraction
from many import Infeasible, protect

PAGES = (1, 2, 3, 1)
ORDERS = (
    (0, 1, 2, 3),  # newest first
    (1, 0, 3, 2),  # billing desk
    (2, 3, 0, 1),  # support desk
)
RECENT = Fraction(4, 3)
BILLING = Fraction(3, 2)


def demo():
    for a, b in [(None, None), (RECENT, None), (None, BILLING), (RECENT, BILLING)]:
        plan = protect(PAGES, ORDERS, [a, b, None])
        print("Caps", a, b, "   fixed", plan.fixed.ratio, "   expected", plan.lottery.ratio)

    print("Solo minima", *plan.best)
    print("Absolute limits", *plan.limits)
    print("Fixed order", plan.fixed.order)
    print("Expected pages by shard", *plan.lottery.expected)
    for probability, order in plan.lottery.support():
        print("Probability", probability, "   order", order)

    print("\nTwo conflicting one-page priorities")
    for factor in [Fraction(3, 2), Fraction(4, 3)]:
        plan = protect([1, 1], [[0, 1], [1, 0]], [factor]*2)
        print("Caps", factor, factor)
        for kind, result in [("Fixed", plan.fixed), ("Expected", plan.lottery)]:
            if isinstance(result, Infeasible):
                print(kind, "infeasible on", result.prefix, "with", result.required, ">", result.allowed)
            else:
                print(kind, "ratio", result.ratio)


if __name__ == "__main__":
    demo()
