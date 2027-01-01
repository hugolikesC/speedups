"""How evenly can three technicians share emergency hours with occasional absences and mandatory rest after each call?"""


def initial(seed):
    return (seed + 1, seed % 3, seed // 3 % 10, seed // 30 % 10, seed // 300 % 10)


def step(pulse, resting, alice, bob, cam):
    pulse = pulse * 16807 % 2147483647
    absent = pulse % 6
    hours = 1 + pulse // 11 % 10

    # Select the eligible technician with the fewest hours, breaking ties by roster order.
    winner = 3
    lightest = 0
    if resting != 0 and absent != 0:
        winner = 0
        lightest = alice
    if resting != 1 and absent != 1 and (winner == 3 or bob < lightest):
        winner = 1
        lightest = bob
    if resting != 2 and absent != 2 and (winner == 3 or cam < lightest):
        winner = 2

    if winner == 0:
        alice += hours
    elif winner == 1:
        bob += hours
    else:
        cam += hours
    return (pulse, winner, alice, bob, cam)


def control(state, ticks):
    pulse, resting, alice, bob, cam = state
    for _ in range(ticks):
        pulse = pulse * 16807 % 2147483647
        absent = pulse % 6
        hours = 1 + pulse // 11 % 10
        # The rest rule leaves just two candidates before absence checks.
        if resting == 0:
            if absent == 2 or (absent != 1 and bob <= cam):
                bob += hours
                resting = 1
            else:
                cam += hours
                resting = 2
        elif resting == 1:
            if absent == 2 or (absent != 0 and alice <= cam):
                alice += hours
                resting = 0
            else:
                cam += hours
                resting = 2
        elif absent == 1 or (absent != 0 and alice <= bob):
            alice += hours
            resting = 0
        else:
            bob += hours
            resting = 1
    return (pulse, resting, alice, bob, cam)
