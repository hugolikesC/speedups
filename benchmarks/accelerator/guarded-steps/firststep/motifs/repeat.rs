//! Find an exact repeated region, with no hash or retained state.
//! Every qualifying run covers [START, input.len()/2). Search this common
//! interior once, then extend to the first mismatch in each direction.

const START: usize = 8192;
const MAX: usize = 1024;

// Any period in 1..=1024 has a multiple in 513..=1024. Test eight such
// displacements together at three separated bytes. A zero lane in the OR
// means all three agree. This is only a rejection test.
fn plausible(s: &[u8]) -> bool {
    const LO: u64 = 0x7f7f_7f7f_7f7f_7f7f;
    let splat = |x| u64::from_ne_bytes([x; 8]);
    let (a, b, c) = (splat(s[0]), splat(s[512]), splat(s[1024]));
    let (words, _) = s[513..2049].as_chunks::<8>();
    (0..64).any(|i| {
        let diff = (u64::from_ne_bytes(words[i]) ^ a)
            | (u64::from_ne_bytes(words[i + 64]) ^ b)
            | (u64::from_ne_bytes(words[i + 128]) ^ c);
        // At most 254 per lane, so no carry across a byte boundary.
        ((diff & LO) + LO) | diff | LO != u64::MAX
    })
}

// On padded records many candidate displacements can share both samples.
// Use the longest proper border to obtain the minimum period in linear time.
#[cold]
fn border(s: &[u8]) -> usize {
    let mut lengths = [0u16; 2 * MAX];
    let mut k = 0;
    for i in 1..s.len() {
        while k > 0 && s[i] != s[k] {
            k = lengths[k - 1] as usize;
        }
        if s[i] == s[k] {
            k += 1;
        }
        lengths[i] = k as u16;
    }
    s.len() - k
}

fn local_period(s: &[u8]) -> Option<usize> {
    let mut failures = 0;
    for p in 1..=MAX {
        if s[..8] != s[p..p + 8] || s[MAX - 8..MAX] != s[p + MAX - 8..p + MAX] {
            continue;
        }
        if s[..s.len() - p] == s[p..] {
            return Some(p);
        }
        failures += 1;
        if failures == 4 {
            let d = border(s);
            return (d <= MAX).then_some(d);
        }
    }
    None
}

// Check only the next unverified slice, never the entire growing prefix.
// A mismatch in a slice of length k leaves at most k-1 possible matches.
fn extend(mut available: usize, equal: impl Fn(usize, usize) -> bool) -> usize {
    let mut matched = 0;
    while available != 0 {
        let k = available.div_ceil(2);
        if equal(matched, k) {
            matched += k;
            available -= k;
        } else {
            available = k - 1;
        }
    }
    matched
}

/// Return (start, period, full copies). Both header and tail are unclaimed.
pub fn find(input: &[u8]) -> Option<(usize, usize, usize)> {
    if input.len() < 65_536 {
        return None;
    }
    let middle = input.len() / 2;
    let s = &input[START..middle];
    if !plausible(s) {
        return None;
    }
    let p = local_period(&s[..2 * MAX])?;

    // If a longer period q <= MAX spans this core, every residue modulo q
    // has a pair i, i+p inside the core. The equality therefore extends
    // across that whole q-periodic run. No retry at a larger q is needed.
    if s[..s.len() - p] != s[p..] {
        return None;
    }
    let start = START
        - extend(START, |seen, k| {
            let end = START - seen;
            input[end - k..end] == input[end - k + p..end + p]
        });
    let end = middle
        + extend(input.len() - middle, |seen, k| {
            let i = middle + seen;
            input[i..i + k] == input[i - p..i - p + k]
        });
    let blocks = (end - start) / p;
    (blocks >= 16 && blocks * p >= middle).then_some((start, p, blocks))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn tape(header: usize, period: usize, blocks: usize, tail: usize) -> Vec<u8> {
        let mut row = vec![0; period];
        row[period / 2] = 1;
        let mut v = vec![2; header];
        v.extend(row.repeat(blocks));
        v.resize(v.len() + tail, 3);
        v
    }

    #[test]
    fn exact_boundaries_and_padded_rows() {
        for (a, p, n, t) in [
            (0, 1, 65536, 0),
            (8192, 1024, 56, 0),
            (8192, 1024, 32, 24576),
            (133, 991, 74, 16),
            (1, 3, 22000, 9),
            (7191, 512, 120, 13),
        ] {
            let v = tape(a, p, n, t);
            assert_eq!(find(&v), Some((a, p, n)));
            assert!(v[a..a + n * p]
                .chunks_exact(p)
                .all(|row| row == &v[a..a + p]));
        }
        assert_eq!(find(&tape(0, 1, 65535, 0)), None);
        assert_eq!(find(&tape(8193, 1, 65536, 0)), None);
        assert_eq!(find(&tape(8192, 1024, 32, 24578)), None);
        assert_eq!(find(&tape(0, 1025, 80, 0)), None);
    }

    #[test]
    fn first_corruption_and_incomplete_last_copy() {
        let mut v = tape(0, 16, 5000, 0);
        v[8191] = 99;
        v[77001] = 98;
        assert_eq!(find(&v), Some((8192, 16, (77001 - 8192) / 16)));
        v[30000] = 97;
        assert_eq!(find(&v), None);
    }

    #[test]
    fn a_single_mismatch_cannot_be_crossed() {
        for i in [0, 8191, 8192, 16384, 32767, 32768, 65535] {
            let mut v = vec![0; 65536];
            v[i] = 1;
            let expected = if i < START {
                Some((i + 1, 1, v.len() - i - 1))
            } else if i >= 32768 {
                Some((0, 1, i))
            } else {
                None
            };
            assert_eq!(find(&v), expected);
        }
    }
}
