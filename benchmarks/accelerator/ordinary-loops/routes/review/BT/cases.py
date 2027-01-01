"""A fixed route can give the wrong charge when loop variables change roles.
Python resets the for target each turn. Tuple expressions read left to right,
then stores run left to right, so a later index can see a newly bound state.
A rebound table affects future reads. Writes through an alias survive errors.
"""


def departure(n, state0, links, fees):
    state = state0
    total = 9
    for step in range(n):
        state, total = links[state], total + fees[state]
    return total


def arrival(n, state0, links, fees):
    state = state0
    total = 9
    for step in range(n):
        state = links[state]
        total += fees[state]
    return total


def early_store(n, state0, links, fees):
    state = state0
    total = 9
    for step in range(n):
        state, total = (state := links[state]), total + fees[state]
    return total


def save_departure(n, state0, links, fees):
    state = state0
    total = 9
    for step in range(n):
        state, step = links[state], state
        total += fees[step]
    return total


def reset_total(n, state0, links, fees):
    state = state0
    total = 9
    for total in range(n):
        total += fees[state]
        state = links[state]
    return total


def reset_state(n, state0, links, fees):
    state = state0
    total = 9
    for state in range(n):
        total += fees[state]
        state = links[state]
    return total


def shadow_table(n, state0, links, fees):
    state = state0
    total = 9
    for links in range(n):
        total += fees[state]
        state = links[state]
    return total


def swap_tables(n, state0, links, fees):
    state = state0
    total = 9
    for step in range(n):
        total += fees[state]
        state, links, fees = links[state], fees, links
    return total


def replace_links(n, state0, links, fees):
    state = state0
    total = 9
    for step in range(n):
        total += fees[state]
        state = (links := links[::-1])[state]
    return total


def back_link(n, state0, links, fees):
    state = state0
    total = 9
    for step in range(n):
        total += fees[state]
        state, links[state] = links[state], state
    return total


def cases():
    links = (1, 2, 0)
    fees = (5, -4, 11)
    route = (701, 0, links, fees)
    shared = list(links)
    return (
        (departure, route, {}),
        (arrival, route, {}),
        (early_store, route, {}),
        (save_departure, route, {}),
        (reset_total, route, {}),
        (reset_total, (0, 2, links, fees), {}),
        (reset_state, (600, 2, (0,) * 600, fees * 200), {}),
        (reset_state, route, {}),
        (shadow_table, route, {}),
        (shadow_table, (0, 1, links, fees), {}),
        (swap_tables, (617, 0, links, (2, 0, 1)), {}),
        (replace_links, route, {}),
        (back_link, (701, 0, shared, shared), {}),
        (back_link, (4, 0, [1, 2, 0], (5,)), {}),
        (back_link, (1, 0, links, fees), {}),
        (back_link, (1, 0, list(links), fees), {}),
    )
