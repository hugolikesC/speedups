"""Check even and odd rosters and a deliberately broken rotation."""
from random import Random

from balance import blocked_orders, check_balance


def main():
    for n in range(1, 38):
        for seed in (0, 1, 399989, 149297):
            roster = {str(i): None for i in range(n)}
            schedule = list(blocked_orders(roster, Random(seed)))
            if len(schedule) != 2 + 2*n or any(t != (i >= 2) for i, (t, _) in enumerate(schedule)):
                raise AssertionError("wrong number of warmups or timing rounds")
            rounds = [seq for flag, seq in schedule if flag]
            check_balance(rounds, list(roster))
            if n > 1:
                rounds[0][0], rounds[0][-1] = rounds[0][-1], rounds[0][0]
                try:
                    check_balance(rounds, list(roster))
                except ValueError:
                    pass
                else:
                    raise AssertionError("corrupt rotation accepted")
    print("148 round schedules and 144 corrupted controls checked")


if __name__ == "__main__":
    main()
