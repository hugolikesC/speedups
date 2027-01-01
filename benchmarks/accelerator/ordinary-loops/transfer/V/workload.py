"""Estimate caption delay costs during a live broadcast.

Once a second the service checks for audio batches without matching subtitles.
It credits each affected viewer in millionths of a dollar. The audience grows
by a fixed number of viewers per second during the forecast.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    seconds = rng.choice((4, 5, 6))
    batch_ms = 1000 * seconds
    sample_rate = rng.choice((32000, 44100, 48000))
    batch_samples = sample_rate * seconds

    # Both clocks advance in real time. Use 10 ms steps so every initial
    # audio position is a whole sample, even at 44.1 kHz.
    caption_ms = rng.randrange(0, batch_ms, 10)
    lag_ms = rng.randrange(400 * seconds, 600 * seconds + 1, 10)
    audio_samples = (caption_ms + lag_ms) * sample_rate // 1000
    viewers = rng.randint(80, 1200)
    joins = rng.randint(1, 8)
    credit = rng.randint(2, 15)
    return n, caption_ms, batch_ms, audio_samples, batch_samples, sample_rate, viewers, joins, credit


def total(slots, caption_ms, batch_ms, audio_samples, batch_samples, sample_rate, viewers, joins, credit):
    cost = 0
    for slot in range(slots):
        if (1000 * slot + caption_ms) // batch_ms < (sample_rate * slot + audio_samples) // batch_samples:
            cost += credit * (viewers + joins * slot)
    return cost


def check(slots, caption_ms, batch_ms, audio_samples, batch_samples, sample_rate, viewers, joins, credit):
    # For each batch, find its first audio slot and its first captioned
    # slot. Count the audience over the gap with an arithmetic series.
    last_sample = audio_samples + (slots - 1) * sample_rate
    viewer_seconds = 0
    covered = 0
    for batch in range(1, last_sample // batch_samples + 1):
        samples_needed = batch * batch_samples - audio_samples
        ms_needed = batch * batch_ms - caption_ms
        start = max(covered, (samples_needed + sample_rate - 1) // sample_rate)
        end = min(slots, (ms_needed + 999) // 1000)
        if start < end:
            count = end - start
            viewer_seconds += count * viewers + joins * count * (start + end - 1) // 2
            covered = end
    return credit * viewer_seconds
