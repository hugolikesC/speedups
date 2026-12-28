"""Each plan uses four pieces. True means the first four reports after the
initial list name less than a quarter of all pieces on average. False means
broader edits or no later reports. One widely used piece can affect many cues.
"""


def group(payload):
    setup, reports = payload
    pieces = setup[0]
    sample = reports[1:5]
    edits = sum(len(report) for report in sample)
    return 4 * edits < len(pieces) * len(sample)
