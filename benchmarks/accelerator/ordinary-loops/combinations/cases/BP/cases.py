"""Route fees with reused names and editable tables.
Loop targets can replace fees, states or totals. Table edits affect subsequent
visits and survive a later exception.
"""

def change(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total

def same(n, start, links, kinds):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] == kinds[state]:
            total += 2
        state = destination
    return total

def step_fee(n, start, links, kinds, fee):
    total = 0
    state = start
    for fee in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total

def node_fee(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(n):
        fee = links[state]
        if kinds[fee] != kinds[state]:
            total += fee
        state = fee
    return total

def indexed(n, start, links, kinds, fee):
    total = 0
    state = start
    for state in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total

def reset_balance(n, start, links, kinds, fee):
    total = 0
    state = start
    for total in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total

def retag(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
            kinds[destination] = kinds[state]
        state = destination
    return total

def close_links(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        links[state], state = state, destination
    return total

def cases():
    shared = [1, 2, 0]
    return (
        (change, (401, 0, [1, 2, 1], [0, 0, 2], 5), {}),
        (change, (389, 0, [1, 0], [1, 2]), {"fee": 0.1}),
        (change, (0, 7, [], [], None), {}),
        (change, (1, 0, [1, 0], [1, 0], None), {}),
        (change, (400, 1, [9, 1], ["a", "a"], None), {}),
        (same, (405, 0, [1, 2, 0], [3, 3, 4]), {}),
        (same, (385, 0, [0], [1]), {}),
        (step_fee, (389, 0, [1, 0], [0, 1], 13), {}),
        (step_fee, (3, 0, [1, 0], [0, 1], None), {}),
        (node_fee, (401, 0, [1, 2, 1], [3, 4, 9], 3), {}),
        (indexed, (390, 0, [0] * 390, [0, 1] * 195, 3), {}),
        (indexed, (391, 0, [0] * 390, [0, 1] * 195, 3), {}),
        (reset_balance, (388, 0, [1, 2, 1], [0, 1, 0], 7), {}),
        (reset_balance, (391, 0, [0], [0], 7), {}),
        (retag, (389, 0, [1, 2, 0], [2, 3, 4], 5), {}),
        (retag, (411, 0, [1, 2, 3, 0], [5, 6, 7], 2), {}),
        (close_links, (388, 0, [1, 2, 0], [3, 4, 5], 6), {}),
        (close_links, (407, 0, shared, shared, 5), {}),
        (close_links, (1, 0, (1, 0), [1, 0], 7), {}),
    )
