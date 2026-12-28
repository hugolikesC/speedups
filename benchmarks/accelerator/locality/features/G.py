"""True means most sampled uploads revisit a job with a prior proof to edit.
False means first uploads are at least as common. A job can recur yet offer
little reuse if each revision rewrites the whole proof.
"""


def group(payload):
    sample = payload[:min(8, len(payload) // 2)]
    jobs = {frame[0] for frame in sample}
    return 2 * len(jobs) < len(sample)
