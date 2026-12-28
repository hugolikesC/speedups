"""Exhaust all small Boolean inputs and locally relevant predictor states."""

from experiment import GuardedAll, direct


def check():
    trace = []

    def accepts(mask, i):
        trace.append(i)
        return not (mask >> i & 1)

    total = 0
    budget = 5
    for n in range(6):
        for mask in range(1 << n):
            trace.clear()
            assert direct(accepts, mask, n) is (mask == 0)
            d = (mask & -mask).bit_length() if mask else n
            assert len(trace) == d
            for guard in range(n + 2):
                plan = GuardedAll(accepts, n, guard, budget)
                for state in range(n + 1):
                    for p in range(-n, n + 1):
                        for credit in range(budget + 1):
                            plan.previous = state
                            plan.follow[state] = p
                            plan.credit = credit
                            before = plan.follow.copy()
                            trace.clear()
                            answer = plan(mask)
                            assert answer is (mask == 0)
                            a = len(trace)
                            assert len(set(trace)) == a <= n
                            assert all(0 <= i < n for i in trace)
                            assert a <= d + 1 and (a <= d or d > guard)
                            loss = max(0, a - d)
                            assert 0 <= plan.credit <= budget
                            assert budget * loss + plan.credit <= credit + d
                            if d > guard:
                                assert plan.previous == (n if answer else trace[-1])
                                before[state] = plan.follow[state]
                            else:
                                assert plan.previous == state and plan.credit == credit
                            assert plan.follow == before
                            total += 1
    print("Checked", total, "state/input combinations.")


if __name__ == "__main__":
    check()
