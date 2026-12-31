use std::collections::HashMap;

const BUCKETS: usize = 1 << 16;
const END: usize = usize::MAX;

fn code(gram: &[u8]) -> usize {
    if gram.len() == 2 {
        return u16::from_le_bytes([gram[0], gram[1]]) as usize;
    }
    // Longer grams can collide. Only a full word comparison confirms a hit.
    gram.iter()
        .fold(0u16, |v, &b| v.wrapping_mul(31).wrapping_add(b as u16)) as usize
}

// Counting sort places each bucket's positions in increasing order.
struct Index {
    width: usize,
    offsets: Vec<usize>,
    positions: Vec<usize>,
}

impl Index {
    fn new(data: &[u8], width: usize) -> Self {
        let mut offsets = vec![0; BUCKETS + 1];
        for gram in data.windows(width) {
            offsets[code(gram)] += 1;
        }
        for k in 1..=BUCKETS {
            offsets[k] += offsets[k - 1];
        }
        let mut positions = vec![0; offsets[BUCKETS]];
        for (i, gram) in data.windows(width).enumerate().rev() {
            let next = &mut offsets[code(gram)];
            *next -= 1;
            positions[*next] = i;
        }
        Self {
            width,
            offsets,
            positions,
        }
    }

    fn bucket(&self, word: &[u8]) -> &[usize] {
        let k = code(&word[..self.width]);
        &self.positions[self.offsets[k]..self.offsets[k + 1]]
    }

    fn anchor(&self, word: &[u8]) -> (usize, &[usize]) {
        let mut best = (0, self.bucket(word));
        for offset in 1..=word.len() - self.width {
            if best.1.is_empty() {
                break;
            }
            let hits = self.bucket(&word[offset..]);
            if hits.len() < best.1.len() {
                best = (offset, hits);
            }
        }
        best
    }
}

#[derive(Clone, Copy)]
enum Search<'a> {
    Direct,
    Anchor(usize, &'a [usize]),
    Bits(&'a [u64; 256], Option<u64>),
}

// Only starts in [left, stop) count. A match may extend past stop.
fn count(data: &[u8], word: &[u8], left: usize, stop: usize, mode: &mut Search<'_>) -> u32 {
    let m = word.len();
    if m == 1 {
        return data[left..stop].iter().filter(|&&b| b == word[0]).count() as u32;
    }
    let bytes = &data[left..stop + m - 1];
    match *mode {
        Search::Anchor(offset, hits) if stop - left >= 16 => {
            let a = hits.partition_point(|&p| p < left + offset);
            let b = hits.partition_point(|&p| p < stop + offset);
            if m == 2 {
                return (b - a) as u32;
            }
            hits[a..b]
                .iter()
                .filter(|&&p| data[p - offset..].starts_with(word))
                .count() as u32
        }
        Search::Bits(masks, ref mut carry) => {
            // Within a component the previous interval already consumed m-1
            // bytes here. Bit j tracks a matching prefix of length j+1.
            let (fresh, mut state) = match *carry {
                Some(s) => (&bytes[m - 1..], s),
                None => (bytes, 0),
            };
            let mut matches = 0;
            for &byte in fresh {
                state = ((state << 1) | 1) & masks[byte as usize];
                matches += (state >> (m - 1)) as u32;
            }
            *carry = Some(state);
            matches
        }
        _ => bytes.windows(m).filter(|&part| part == word).count() as u32,
    }
}

pub fn solve(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) -> Vec<u32> {
    let mut answers = vec![0; requests.len()];
    let mut previous = vec![END; requests.len()];
    let mut groups = HashMap::new();
    let mut demand = [0usize; 2];
    for (i, &(left, right, ref word)) in requests.iter().enumerate() {
        if right - left < word.len() {
            continue;
        }
        // Link by borrowed word so singleton groups need no separate allocation.
        let (head, work) = groups.entry(word.as_slice()).or_insert((END, 0));
        previous[i] = *head;
        *head = i;
        let starts = right - left + 1 - word.len();
        if word.len() >= 2 && starts >= 64 {
            let extra = starts.min(data.len() - *work);
            *work += extra;
            demand[usize::from(word.len() >= 8)] += extra;
        }
    }

    // One very popular word contributes at most one data length to the estimate.
    let build = |width| {
        (demand[usize::from(width == 8)] > 8 * (data.len() + BUCKETS))
            .then(|| Index::new(data, width))
    };
    let indexes = [build(2), build(8)];
    let mut masks = [0u64; 256];
    let mut events = Vec::new();
    for (word, (head, work)) in groups {
        let mode = if work == 0 {
            Search::Direct
        } else {
            let index = &indexes[usize::from(word.len() >= 8)];
            match index.as_ref().map(|idx| idx.anchor(word)) {
                Some((_, [])) => continue,
                Some((offset, hits)) if word.len() == 2 || hits.len() * 8 <= data.len() => {
                    Search::Anchor(offset, hits)
                }
                _ => {
                    masks.fill(0);
                    for (j, &byte) in word.iter().enumerate() {
                        masks[byte as usize] |= 1u64 << j;
                    }
                    Search::Bits(&masks, None)
                }
            }
        };

        let trim = word.len() - 1;
        let mut scan = mode;
        if previous[head] == END {
            let (l, r, _) = requests[head];
            answers[head] = count(data, word, l, r - trim, &mut scan);
            continue;
        }

        events.clear();
        let mut i = head;
        while i != END {
            let (l, r, _) = requests[i];
            events.push((l, true, i));
            events.push((r - trim, false, i));
            i = previous[i];
        }
        // Close before opening at an equal boundary. Gaps reset the prefix.
        events.sort_unstable_by_key(|&(pos, open, _)| (pos, open));
        let (mut active, mut last, mut prefix) = (0usize, 0, 0u32);
        for &(pos, open, id) in &events {
            if active != 0 && last < pos {
                prefix += count(data, word, last, pos, &mut scan);
            }
            if open {
                if active == 0 {
                    prefix = 0;
                    scan = mode;
                }
                answers[id] = prefix;
                active += 1;
            } else {
                answers[id] = prefix - answers[id];
                active -= 1;
            }
            last = pos;
        }
    }
    answers
}

#[cfg(test)]
mod tests {
    use super::solve;

    type Request = (usize, usize, Vec<u8>);

    fn oracle(data: &[u8], requests: &[Request]) -> Vec<u32> {
        requests
            .iter()
            .map(|(l, r, w)| (*l..*r).filter(|&i| data[i..*r].starts_with(w)).count() as u32)
            .collect()
    }

    #[test]
    fn boundaries_and_overlaps() {
        assert_eq!(solve(&[], &[]), Vec::<u32>::new());
        assert_eq!(solve(&[], &[(0, 0, vec![0])]), vec![0]);
        let data = b"abababa";
        let requests = vec![
            (1, 6, b"aba".to_vec()),
            (0, 7, b"aba".to_vec()),
            (0, 3, b"aba".to_vec()),
            (3, 5, b"aba".to_vec()),
            (0, 7, b"bab".to_vec()),
            (4, 7, b"aba".to_vec()),
            (7, 7, vec![b'a']),
            (1, 6, b"aba".to_vec()),
        ];
        assert_eq!(solve(data, &requests), vec![1, 3, 1, 0, 2, 1, 0, 1]);
        let data = [0, 255, 0, 255, 0];
        let requests = vec![(0, 5, vec![0, 255, 0]), (0, 5, vec![0]), (1, 2, vec![255])];
        assert_eq!(solve(&data, &requests), vec![2, 3, 1]);
    }

    #[test]
    fn longest_word_and_full_count() {
        let data = vec![255; 131072];
        let requests = [
            (0, data.len(), vec![255]),
            (0, data.len(), vec![255; 64]),
            (1, 65, vec![255; 64]),
            (2, 66, vec![255; 64]),
            (1, 64, vec![255; 64]),
            (300, 964, vec![255; 64]),
            (1200, 1600, vec![255; 64]),
        ];
        assert_eq!(
            solve(&data, &requests),
            vec![131072, 131009, 1, 1, 0, 601, 337]
        );
    }

    #[test]
    fn connected_and_separate_runs() {
        let mut data: Vec<_> = (0..700).map(|i| (i % 7) as u8).collect();
        data[455] = 255;
        let word = data[..64].to_vec();
        let starts = [
            (300, 301),
            (360, 520),
            (0, 130),
            (50, 300),
            (42, 43),
            (100, 164),
            (301, 350),
            (365, 389),
            (430, 510),
            (360, 520),
            (520, 521),
        ];
        let queries: Vec<_> = starts
            .iter()
            .map(|&(a, b)| (a, b + 63, word.clone()))
            .collect();
        assert_eq!(solve(&data, &queries), oracle(&data, &queries));
        let identical = vec![(0, 5, vec![0, 0]); 32768];
        assert_eq!(solve(&[0; 5], &identical), vec![4; 32768]);
    }

    #[test]
    fn indexed_search() {
        // Enough distinct searches to exercise both posting widths.
        let mut data: Vec<u8> = (0..4096).map(|i| i as u8).collect();
        data[2048..].fill(255);
        data[3072..3074].copy_from_slice(&[31, 77]);
        let present = vec![0, 0, 0, 0, 0, 0, 1, 0];
        let absent = vec![0, 0, 0, 0, 0, 0, 0, 31];
        assert_eq!(super::code(&present), super::code(&absent));
        data[3400..3408].copy_from_slice(&present);
        let mut requests = Vec::new();
        for i in 0..160 {
            for len in [2 + i % 6, 8 + i % 57] {
                let word = data[i..i + len].to_vec();
                requests.push((0, data.len(), word.clone()));
                requests.push((i, i + 260, word));
            }
        }
        requests.extend([
            (0, 4096, present),
            (0, 4096, absent),
            (0, 4096, data[3062..3080].to_vec()),
            (0, 4096, vec![255; 64]),
            (1, 4096, vec![255, 255]),
            (0, 4096, vec![1, 1]),
            (0, 4096, vec![254, 255, 255, 255]),
            (0, 4096, vec![255, 255, 0, 1]),
            (0, 3074, vec![255, 255, 31, 77]),
            (3070, 4096, vec![255, 255, 31, 77]),
            (3071, 4096, vec![255, 255, 31, 77]),
        ]);
        assert_eq!(solve(&data, &requests), oracle(&data, &requests));
    }

    #[test]
    fn seeded_differential() {
        for seed in 1..=256u64 {
            let mut state = seed;
            let mut pick = |limit: usize| {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                (state >> 32) as usize % limit
            };
            let n = pick(321);
            let alphabet = [1, 2, 9, 256][pick(4)];
            let data: Vec<_> = (0..n).map(|_| pick(alphabet) as u8).collect();
            let mut pool = Vec::new();
            for j in 0..12 {
                let len = if j < 3 { [1, 2, 64][j] } else { 1 + pick(64) };
                if len <= n && j % 4 != 3 {
                    let start = pick(n + 1 - len);
                    pool.push(data[start..start + len].to_vec());
                } else {
                    pool.push((0..len).map(|_| pick(alphabet) as u8).collect());
                }
            }
            let mut requests = Vec::new();
            for _ in 0..pick(81) {
                let (a, b) = (pick(n + 1), pick(n + 1));
                let (l, r) = if pick(5) == 0 {
                    (0, n)
                } else {
                    (a.min(b), a.max(b))
                };
                requests.push((l, r, pool[pick(pool.len())].clone()));
            }
            assert_eq!(
                solve(&data, &requests),
                oracle(&data, &requests),
                "seed {seed}"
            );
        }
    }
}
