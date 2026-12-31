// Offline overlapping word counts using rare fragments and sorted positions.
use std::collections::HashMap;

const PAIR_BINS: usize = 1 << 16;

struct Query<'a> {
    word: &'a [u8],
    lo: usize,
    end: usize, // Exclusive upper bound on legal match starts.
    id: usize,
}

fn between(positions: &[usize], low: usize, end: usize) -> &[usize] {
    let start = positions.partition_point(|&p| p < low);
    let rest = &positions[start..];
    &rest[..rest.partition_point(|&p| p < end)]
}

// A byte or a pair with the full 16-bit range has a unique bucket.
// All other buckets are just filters.
fn slot(fragment: &[u8], mask: usize) -> usize {
    let key = match fragment.len() {
        1 => return fragment[0] as usize,
        2 => {
            let pair = u16::from_le_bytes(fragment.try_into().unwrap());
            if mask == PAIR_BINS - 1 {
                return pair as usize;
            }
            pair as u64
        }
        4 => u32::from_le_bytes(fragment.try_into().unwrap()) as u64,
        8 => u64::from_le_bytes(fragment.try_into().unwrap()),
        _ => unreachable!(),
    };
    ((key.wrapping_mul(0x9e37_79b9_7f4a_7c15) >> 48) as usize) & mask
}

struct Index {
    offsets: Vec<usize>,
    positions: Vec<usize>,
}

impl Index {
    fn new(data: &[u8], width: usize) -> Self {
        let bins = if width == 1 {
            256
        } else {
            data.len().next_power_of_two().clamp(256, PAIR_BINS)
        };
        let mut offsets = vec![0; bins + 1];
        for fragment in data.windows(width) {
            offsets[slot(fragment, bins - 1)] += 1;
        }
        for i in 1..=bins {
            offsets[i] += offsets[i - 1];
        }
        // Fill backwards from each bucket's end, leaving its starting offset.
        let mut positions = vec![0; offsets[bins]];
        for (pos, fragment) in data.windows(width).enumerate().rev() {
            let cursor = &mut offsets[slot(fragment, bins - 1)];
            *cursor -= 1;
            positions[*cursor] = pos;
        }
        Self { offsets, positions }
    }

    fn bucket(&self, fragment: &[u8]) -> &[usize] {
        let i = slot(fragment, self.offsets.len() - 2);
        &self.positions[self.offsets[i]..self.offsets[i + 1]]
    }

    fn anchor(&self, word: &[u8], width: usize) -> (usize, &[usize]) {
        let mut best = (0, self.bucket(&word[..width]));
        for (offset, fragment) in word.windows(width).enumerate().skip(1) {
            if best.1.is_empty() {
                break;
            }
            let positions = self.bucket(fragment);
            if positions.len() < best.1.len() {
                best = (offset, positions);
            }
        }
        best
    }
}

// If many words share crowded anchors, scan a length once for all remaining words.
fn dense(data: &[u8], queries: &[Query], out: &mut [u32]) {
    let mut lists: HashMap<&[u8], Vec<usize>> = HashMap::new();
    for q in queries {
        lists.entry(q.word).or_default();
    }
    for (i, word) in data.windows(queries[0].word.len()).enumerate() {
        if let Some(list) = lists.get_mut(word) {
            list.push(i);
        }
    }
    for q in queries {
        out[q.id] = between(&lists[q.word], q.lo, q.end).len() as u32;
    }
}

fn by_length(data: &[u8], width: usize, index: &Index, queries: &[Query], out: &mut [u32]) {
    let mut budget = 8 * data.len();
    let mut done = 0;
    let mut hits = Vec::new();
    for group in queries.chunk_by(|a, b| a.word == b.word) {
        let word = group[0].word;
        let (offset, positions) = index.anchor(word, width);
        if !positions.is_empty() {
            let first = &group[0];
            let (mut low, mut end) = (first.lo, first.end);
            let mut identical = true;
            for q in &group[1..] {
                identical &= (q.lo, q.end) == (first.lo, first.end);
                low = low.min(q.lo);
                end = end.max(q.end);
            }
            let candidates = between(positions, low + offset, end + offset);
            if candidates.len() > budget {
                dense(data, &queries[done..], out);
                return;
            }
            budget -= candidates.len();
            let matches = candidates
                .iter()
                .map(|&p| p - offset)
                .filter(|&p| &data[p..p + word.len()] == word);
            if identical {
                let count = matches.count() as u32;
                for q in group {
                    out[q.id] = count;
                }
            } else {
                hits.clear();
                hits.extend(matches);
                for q in group {
                    out[q.id] = between(&hits, q.lo, q.end).len() as u32;
                }
            }
        }
        done += group.len();
    }
}

pub fn solve(data: &[u8], requests: &[(usize, usize, Vec<u8>)]) -> Vec<u32> {
    let mut out = vec![0; requests.len()];
    let mut batches: [Vec<Query>; 4] = Default::default();
    for (id, (l, r, word)) in requests.iter().enumerate() {
        if r - l < word.len() {
            continue;
        }
        let tier = match word.len() {
            1 => 0,
            2..=3 => 1,
            4..=7 => 2,
            _ => 3,
        };
        batches[tier].push(Query {
            word,
            lo: *l,
            end: r - word.len() + 1,
            id,
        });
    }

    for (tier, mut batch) in batches.into_iter().enumerate() {
        let work: u64 = batch.iter().map(|q| (q.end - q.lo) as u64).sum();
        if work <= 2 * data.len() as u64 {
            for q in batch {
                out[q.id] = data[q.lo..q.end + q.word.len() - 1]
                    .windows(q.word.len())
                    .filter(|&s| s == q.word)
                    .count() as u32;
            }
            continue;
        }
        let width = 1 << tier;
        let index = Index::new(data, width);
        // With a unique bucket per possible word, count positions directly.
        if width == 1 || (width == 2 && index.offsets.len() == PAIR_BINS + 1) {
            batch.retain(|q| {
                if q.word.len() != width {
                    return true;
                }
                out[q.id] = between(index.bucket(q.word), q.lo, q.end).len() as u32;
                false
            });
        }
        // Lexicographic order groups first bytes and then whole words per length.
        batch.sort_unstable_by_key(|q| (q.word.len(), q.word));
        for group in batch.chunk_by(|a, b| a.word.len() == b.word.len()) {
            by_length(data, width, &index, group, &mut out);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    type Request = (usize, usize, Vec<u8>);

    fn oracle(data: &[u8], requests: &[Request]) -> Vec<u32> {
        requests
            .iter()
            .map(|(l, r, word)| {
                let mut count = 0;
                for start in *l..*r {
                    if start + word.len() > *r {
                        break;
                    }
                    if (0..word.len()).all(|i| data[start + i] == word[i]) {
                        count += 1;
                    }
                }
                count
            })
            .collect()
    }

    #[test]
    fn short_and_overlapping() {
        assert_eq!(solve(b"", &[]), Vec::<u32>::new());
        assert_eq!(solve(b"", &[(0, 0, vec![0])]), [0]);
        let requests = [
            (0, 5, b"aa".to_vec()),
            (1, 5, b"aa".to_vec()),
            (0, 2, b"aa".to_vec()),
            (0, 1, b"aa".to_vec()),
            (5, 5, b"a".to_vec()),
            (0, 5, b"aaa".to_vec()),
            (0, 5, b"aaaaa".to_vec()),
            (2, 5, b"aa".to_vec()),
        ];
        assert_eq!(solve(b"aaaaa", &requests), [4, 3, 1, 0, 0, 3, 1, 2]);
        assert_eq!(
            solve(
                &[0, 255, 0, 255, 0],
                &[(0, 5, vec![0, 255, 0]), (1, 4, vec![255, 0, 255])]
            ),
            [2, 1]
        );
    }

    #[test]
    fn rare_suffix_on_a_window_boundary() {
        let mut data = vec![b'a'; 100];
        data.push(b'b');
        let index = Index::new(&data, 2);
        assert_eq!(index.anchor(b"aab", 2).0, 1);
        let mut requests = vec![(0, 101, b"aab".to_vec()); 4];
        for (l, r) in [(0, 100), (98, 101), (99, 101), (45, 101)] {
            requests.push((l, r, b"aab".to_vec()));
        }
        assert_eq!(solve(&data, &requests), [1, 1, 1, 1, 0, 1, 0, 1]);
    }

    #[test]
    fn crowded_anchor_with_false_positives() {
        // Enough different pairs share a hot bucket to force the dense path.
        let mut pairs: Vec<_> = (1..=u16::MAX)
            .map(u16::to_le_bytes)
            .filter(|p| slot(p, 255) == slot(&[0, 0], 255))
            .take(16)
            .collect();
        pairs.sort_unstable();
        assert_eq!(pairs.len(), 16);
        let mut data = vec![0; 128];
        data[126..].copy_from_slice(&pairs[15]);
        let mut requests: Vec<_> = pairs.iter().map(|p| (0, 128, p.to_vec())).collect();
        requests.push((0, 128, vec![0, 0]));
        requests.push((0, 127, pairs[15].to_vec()));
        requests.push((126, 128, pairs[15].to_vec()));
        assert_eq!(solve(&data, &requests), oracle(&data, &requests));
    }

    #[test]
    fn byte_and_word_extremes() {
        let data: Vec<_> = (0..=255u8).cycle().take(512).collect();
        let mut requests: Vec<_> = (0..=255u8).map(|b| (0, 512, vec![b])).collect();
        for m in 1..=64 {
            let word = data[512 - m..].to_vec();
            requests.push((0, 512, word.clone()));
            requests.push((512 - m, 512, word.clone()));
            requests.push((513 - m, 512, word));
        }
        assert_eq!(solve(&data, &requests), oracle(&data, &requests));

        let n = 131_072;
        let data = vec![255; n];
        let mut requests = Vec::new();
        for m in [1, 2, 64] {
            requests.extend(vec![(0, n, vec![255; m]); 3]);
        }
        requests.push((0, n, vec![255, 0]));
        requests.push((0, n, vec![0, 255]));
        requests.push((n - 3, n, vec![255; 3]));
        requests.push((n - 64, n, vec![255; 64]));
        assert_eq!(
            solve(&data, &requests),
            [131072, 131072, 131072, 131071, 131071, 131071, 131009, 131009, 131009, 0, 0, 1, 1]
        );
    }

    #[test]
    fn seeded_differential() {
        for seed in 0..224 {
            let mut state = seed as u64;
            let mut draw = |bound: usize| {
                state = state
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                (state >> 32) as usize % bound
            };
            let n = draw(129);
            let alphabet = [1, 2, 4, 16, 256][seed % 5];
            let data: Vec<_> = (0..n).map(|_| draw(alphabet) as u8).collect();
            let mut requests: Vec<Request> = Vec::new();
            for j in 0..52 {
                let (l, r) = if j % 3 == 0 {
                    (0, n)
                } else {
                    let x = draw(n + 1);
                    let y = draw(n + 1);
                    (x.min(y), x.max(y))
                };
                let m = [1, 2, 3, 4, 7, 8, 9, 64, 1 + draw(64)][draw(9)];
                let word = if j > 0 && draw(4) == 0 {
                    requests[draw(j)].2.clone()
                } else if m <= n && draw(3) != 0 {
                    let pos = draw(n - m + 1);
                    data[pos..pos + m].to_vec()
                } else {
                    (0..m).map(|_| draw(alphabet) as u8).collect()
                };
                requests.push((l, r, word));
            }
            assert_eq!(
                solve(&data, &requests),
                oracle(&data, &requests),
                "seed {seed}"
            );
        }
    }
}
