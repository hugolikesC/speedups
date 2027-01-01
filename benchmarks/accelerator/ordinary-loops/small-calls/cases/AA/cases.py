"""Small position errors can start a long fixed scan, while large errors
can occur on a short one. The calibration reading taken before the loop
uses the opening coordinates. After the loop it uses the updated ones.
"""


def full_scan(x, y, z):
    error = 0
    for tick in range(4096):
        error += x * x + y * y + z * z
        x += 1
        y -= 2
        z += 3
    return error


def window(x, y, z, n=385):
    error = 0
    for tick in range(n):
        error += x * x + y * y + z * z
        x += 1
        y -= 2
        z += 3
    return error


def opening(left, right, drift):
    calibration = (left - right) ** 2
    error = 0
    for tick in range(768):
        error += (left - right) ** 2
        left += drift
        right -= 1
    return error + calibration


def closing(left, right, drift):
    error = 0
    for tick in range(768):
        error += (left - right) ** 2
        left += drift
        right -= 1
    calibration = (left - right) ** 2
    return error + calibration


def panel(rows, x, y):
    error = 0
    for row in range(rows):
        for column in range(24):
            error += (row + y) ** 2 + (column + x) ** 2
    return error


def cases():
    return [
        (full_scan, (0, 0, 0), {}),
        (full_scan, (-2, 1), {"z": -1}),
        (full_scan, (None, 0, 0), {}),
        (window, (0, 0, 0), {}),
        (window, (1, -2, 3, 383), {}),
        (window, (1, -2, 3), {"n": 384}),
        (window, (), {"n": 385, "z": 3, "y": -2, "x": 1}),
        (window, (1, -2, 3, 386), {}),
        (window, (10**12, -1, 3, 1), {}),
        (window, (None, 10**12, 0, 0), {}),
        (window, (0, 0, 0, 4), {"n": 385}),
        (opening, (0, 0, 1), {}),
        (closing, (0, 0, 1), {}),
        (opening, (3, -4), {"drift": -2}),
        (closing, (3, -4), {"drift": -2}),
        (panel, (15, 1, -1), {}),
        (panel, (16, 1, -1), {}),
        (panel, (17, 1, -1), {}),
    ]
