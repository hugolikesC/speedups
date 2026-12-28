"""True suggests ticket reuse when the first four refreshes after setup
average fewer than one field edit per two requests. False suggests little
reuse. One shared background edit can still change every ticket.
"""


def group(payload):
    edits = requests = 0
    for changes, jobs in payload[1][1:5]:
        edits += len(changes)
        requests += len(jobs)
    return 2 * edits < requests
