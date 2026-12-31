"""Total squared arrival skew over all quiz buzzer seating arrangements."""

from random import Random


def _formula(left_delay, left_hop, right_delay, right_hop):
    right = ("var", 0)
    controller = ("var", 1)
    left = ("var", 2)
    from_left = ("+", left_delay, ("*", left_hop, ("-", controller, left)))
    from_right = ("+", right_delay, ("*", right_hop, ("-", right, controller)))
    lag = ("-", from_left, from_right)
    return ("*", lag, lag)


def generate(seed, n):
    """Choose device and relay delays in whole microseconds."""
    draw = Random(seed).getrandbits
    expr = _formula(80 + draw(6), 8 + draw(4), 80 + draw(6), 8 + draw(4))
    return ((n,), (0, 1), (0, 0, 1)), expr


def direct(bounds, expr):
    """Visit each left seat, controller and right seat combination once."""
    _, from_left, from_right = expr[1]
    bias = from_left[1] - from_right[1]
    left_hop = from_left[2][1]
    right_hop = from_right[2][1]
    total = 0
    for right in range(bounds[0][0]):
        for controller in range(right):
            # Seat zero is initially the left contestant. Each move toward
            # the controller removes one relay from that contestant's path.
            lag = bias + left_hop * controller - right_hop * (right - controller)
            for left in range(controller):
                total += lag * lag
                lag -= left_hop
    return total
