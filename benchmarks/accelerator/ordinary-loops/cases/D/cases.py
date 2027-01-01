"""Small range tests for signed coordinates, skipped stops and invalid steps."""


def packing_cost(n):
    total = 0
    for i in range(n):
        total += 3 * i * i + 2 * i + 7
    return total


def shelf_lighting(first, stop):
    total = 0
    for level in range(first, stop):
        total += 1 + level * level
    return total


def calibration_error(start, stop, stride=1):
    total = 0
    for offset in range(start, stop, stride):
        total += 2 * offset**3 - 5 * offset + 1
    return total


def schedule_blocks(start, stop, *, stride):
    total = 0
    for minute in range(start, stop, stride):
        total += (minute - 2) // 5
    return total


def panel_exposure(start, stop, row_step, column_step):
    total = 0
    for row in range(start, stop, row_step):
        for column in range(5, -6, column_step):
            total += 40 + 2 * row - column
    return total


def gain_readings(start, stop, stride, trace):
    total = 0
    for setting in range(start, stop, stride):
        # Record the attempted setting even if the reading fails.
        trace[0] += 1
        trace[1] = setting
        total += 60 // setting
    return total


def cases():
    yield packing_cost, (12,), {}
    yield packing_cost, (0,), {}
    yield packing_cost, (-6,), {}
    yield packing_cost, (4.0,), {}
    yield shelf_lighting, (-9, -2), {}
    yield shelf_lighting, (-2, 5), {}
    yield shelf_lighting, (3, -7), {}

    # Include exact and inexact landing points and steps longer than the run.
    yield calibration_error, (-7, 8, 3), {}
    yield calibration_error, (-7, 9), {"stride": 3}
    yield calibration_error, (8, -7, -3), {}
    yield calibration_error, (8, -8, -3), {}
    yield calibration_error, (-2, -13, -4), {}
    yield calibration_error, (2, 11, 4), {}
    yield calibration_error, (-2, 3, 9), {}
    yield calibration_error, (2, -3, -9), {}
    yield calibration_error, (-5, 6, -2), {}
    yield calibration_error, (5, -6), {}
    yield calibration_error, (0, 0, -1), {}
    yield calibration_error, (), {"start": -6, "stop": 2}
    yield calibration_error, (1, 8, True), {}
    yield calibration_error, (1, 8, False), {}
    yield calibration_error, (5, 5, 0), {}
    yield calibration_error, (-4, 6), {"stride": 0}
    yield calibration_error, (1, -2, -1.0), {}
    yield calibration_error, (-1.0, -7, 1), {}
    yield calibration_error, (1, 1.0, 2), {}
    yield calibration_error, (5, 5, 0.0), {}
    yield calibration_error, (0, 5, 2), {}
    yield calibration_error, (6, 0, -2), {}

    yield schedule_blocks, (7, -11), {"stride": -4}
    yield schedule_blocks, (-11, 7), {"stride": 4}
    yield schedule_blocks, (3, -4), {"stride": 0}

    # An invalid inner range matters only when the outer loop enters.
    yield panel_exposure, (-4, 5, 2, -3), {}
    yield panel_exposure, (4, -5, -2, 3), {}
    yield panel_exposure, (4, -5, 2, 0), {}
    yield panel_exposure, (4, -5, -2, 0), {}
    yield panel_exposure, (-3, -3, 0, -1), {}

    yield gain_readings, (-6, 0, 2, [0, None]), {}
    yield gain_readings, (-6, 1, 2, [0, None]), {}
    yield gain_readings, (5, -4, -2, [2, 7]), {}
    yield gain_readings, (4, -4, -2, [2, 7]), {}
    yield gain_readings, (7, -3, 0, [2, 7]), {}
    yield gain_readings, (-4, 8, -1), {"trace": [0, None]}
