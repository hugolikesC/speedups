"""Check when a digit scan or a sequence of charges actually finishes.

A loop else runs on exhaustion, even with no visits. A break on the final
visit still suppresses it and can prevent an invalid next lookup. Extra
updates may skip a digit or refund the charge at the new state.
"""


def digit_bill(n, base):
    total = 3
    for label in range(n):
        value = label
        while value != 0:
            digit = value % base
            total += digit + 1
            value //= base
    return total


def omit_first_digit(n, base):
    total = 3
    for label in range(n):
        value = label
        while value >= base:
            value, digit = divmod(value, base)
            total += digit + 1
    return total


def stop_at_zero(n, base):
    total = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            if digit == 0:
                break
            total += digit
        else:
            total += 2
    return total


def alternate_digits(n, base):
    total = 0
    for value in range(n):
        while value > 0:
            value, digit = divmod(value, base)
            total += digit
            value //= base
    return total


def trip(n, links, fees):
    result = 0
    state = 0
    for step in range(n):
        state, result = links[state], result + fees[state]
    return result


def final_fee(n, links, fees):
    result = 0
    state = 0
    for step in range(n):
        state, result = links[state], result + fees[state]
    else:
        result += fees[state]
    return result


def net_trip(n, links, fees):
    result = 0
    state = 0
    for step in range(n):
        result += fees[state]
        state = links[state]
        result -= fees[state]
    return result


def until_stop(n, links, fees, stop):
    result = 0
    state = 0
    for step in range(n):
        result += fees[state]
        state = links[state]
        if state == stop:
            break
    else:
        result += 9
    return result


def cases():
    cycle = (1, 2, 0)
    terminal = (1, 2, 3)
    fees = (8, -4, 11)
    return (
        (digit_bill, (641, 10), {}),
        (omit_first_digit, (10, 10), {}),
        (omit_first_digit, (641, 10), {}),
        (stop_at_zero, (1, 10), {}),
        (stop_at_zero, (11, 10), {}),
        (stop_at_zero, (603, 10), {}),
        (alternate_digits, (602, 8), {}),
        (trip, (601, cycle, fees), {}),
        (final_fee, (601, cycle, fees), {}),
        (net_trip, (600, cycle, fees), {}),
        (net_trip, (601, cycle, fees), {}),
        (until_stop, (0, terminal, fees, 3), {}),
        (until_stop, (3, terminal, fees, 3), {}),
        (until_stop, (601, terminal, fees), {"stop": 3}),
        (until_stop, (601, terminal, fees), {"stop": 4}),
        (until_stop, (601, cycle, fees, 3), {}),
    )
