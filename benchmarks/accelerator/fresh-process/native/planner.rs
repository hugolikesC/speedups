//! Whole-job dispatch without prior executions or retained application state.
use crate::codec::{Answers, Job, Pair, RectRequest, TextRequest};
use crate::engines;
use std::collections::{HashMap, HashSet};
use std::hash::Hash;

/// Only the performance decision uses a sample. Full equality determines reuse.
fn shared<Q, A>(qs: &[Q], compute: impl FnOnce(&[Q]) -> Vec<A>) -> Vec<A>
where
    Q: Clone + Eq + Hash,
    A: Copy,
{
    if qs.len() < 2 {
        return compute(qs);
    }
    if qs[0] == qs[qs.len() - 1] && qs.iter().all(|x| *x == qs[0]) {
        return vec![compute(&qs[..1])[0]; qs.len()];
    }
    if qs.len() < 256 {
        return compute(qs);
    }
    let distinct = qs.iter().take(128).collect::<HashSet<_>>().len();
    if distinct > 96 {
        return compute(qs);
    }
    let mut index = HashMap::new();
    let mut unique = Vec::new();
    let mut original = Vec::with_capacity(qs.len());
    for q in qs {
        original.push(*index.entry(q).or_insert_with(|| {
            unique.push(q.clone());
            unique.len() - 1
        }));
    }
    let answers = compute(&unique);
    original.into_iter().map(|i| answers[i]).collect()
}

/// A sample can reject this shortcut. Accept only after checking every element.
fn constant<T: Eq + Copy>(xs: &[T]) -> Option<T> {
    let first = *xs.first()?;
    if xs[xs.len() - 1] != first || xs[xs.len() / 2] != first {
        return None;
    }
    xs.iter().all(|v| *v == first).then_some(first)
}

fn rect(rows: &[(i32, i32)], qs: &[RectRequest]) -> Vec<(u32, i64)> {
    let visits: u64 = qs
        .iter()
        .map(|&(l, r, a, b)| if a < b { (r - l) as u64 } else { 0 })
        .sum();
    if visits <= (rows.len() * 4 + qs.len() * 32) as u64 {
        return engines::rect_0::solve(rows, qs);
    }
    if let Some((k, w)) = constant(rows) {
        return qs
            .iter()
            .map(|&(l, r, a, b)| {
                let count = if a <= k && k < b { (r - l) as u32 } else { 0 };
                (count, i64::from(count) * i64::from(w))
            })
            .collect();
    }
    let few = qs
        .iter()
        .take(128)
        .map(|&(_, _, a, b)| (a, b))
        .collect::<HashSet<_>>()
        .len();
    if (2..=12).contains(&few) && qs.len() >= 256 {
        return engines::rect_4::solve(rows, qs);
    }
    engines::rect_2::solve(rows, qs)
}

fn span(values: &[i32], qs: &[Pair]) -> Vec<(i32, i32, i64)> {
    let visits: u64 = qs.iter().map(|&(l, r)| (r - l) as u64).sum();
    if visits <= (values.len() * 4 + qs.len() * 24) as u64 {
        return engines::span_0::solve(values, qs);
    }
    if let Some(v) = constant(values) {
        return qs
            .iter()
            .map(|&(l, r)| {
                if l == r {
                    (i32::MAX, i32::MIN, 0)
                } else {
                    (v, v, i64::from(v) * (r - l) as i64)
                }
            })
            .collect();
    }
    engines::span_4::solve(values, qs)
}

fn text(data: &[u8], qs: &[TextRequest]) -> Vec<u32> {
    let visits: u64 = qs
        .iter()
        .map(|(l, r, word)| (r - l + 1).saturating_sub(word.len()) as u64)
        .sum();
    if visits <= (data.len() * 2 + qs.len() * 16) as u64 {
        return engines::text_0::solve(data, qs);
    }
    if let Some(v) = constant(data) {
        return qs
            .iter()
            .map(|(l, r, word)| {
                if word.iter().all(|&b| b == v) {
                    (r - l + 1).saturating_sub(word.len()) as u32
                } else {
                    0
                }
            })
            .collect();
    }
    let words = qs
        .iter()
        .take(128)
        .map(|t| t.2.as_slice())
        .collect::<HashSet<_>>();
    if words.len() <= 8 {
        return engines::text_1::solve(data, qs);
    }
    engines::text_2::solve(data, qs)
}

fn reach(graph: &[Vec<usize>], qs: &[Pair]) -> Vec<bool> {
    if qs.len() <= 8 {
        return engines::reach_0::solve(graph, qs);
    }
    if qs.iter().all(|x| x.0 == x.1) {
        return vec![true; qs.len()];
    }
    if qs.iter().all(|x| x.0 == qs[0].0) || qs.iter().all(|x| x.1 == qs[0].1) {
        return engines::reach_1::solve(graph, qs);
    }
    engines::reach_2::solve(graph, qs)
}

pub fn solve(job: &Job) -> Answers {
    match job {
        Job::Rect(data, qs) => Answers::Rect(shared(qs, |q| rect(data, q))),
        Job::Span(data, qs) => Answers::Span(shared(qs, |q| span(data, q))),
        Job::Text(data, qs) => Answers::Text(shared(qs, |q| text(data, q))),
        Job::Reach(data, qs) => Answers::Reach(shared(qs, |q| reach(data, q))),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn sample_is_no_proof() {
        let mut xs = vec![7; 640];
        xs[319] = -9;
        assert_eq!(constant(&xs), None);
        let mut qs = vec![1; 512];
        qs[311] = 3;
        let got = shared(&qs, |subset| {
            assert_eq!(subset.len(), 2);
            subset.iter().map(|v| v * 2).collect()
        });
        assert_eq!(got[311], 6);
        assert_eq!(got[310], 2);
        assert_eq!(got[511], 2);
    }
    #[test]
    fn across_constant_inputs() {
        for i in [0, 1, 11, 256, 1024] {
            let mut row = vec![i32::MIN; 1025];
            row[i] = 14;
            let mut data = vec![255; 1025];
            data[i] = 0;
            let mut records = vec![(-2, i32::MAX); 1025];
            records[i] = (1, -40);
            let mut jobs = vec![
                Job::Span(row, (0..480).map(|j| (j, j + 530)).collect()),
                Job::Rect(records, (0..480).map(|j| (j, j + 530, -1, 2)).collect()),
                Job::Text(
                    data,
                    (0..480).map(|j| (j, j + 530, vec![255; 16])).collect(),
                ),
                Job::Reach(vec![vec![1], vec![]], vec![(0, 1); 280]),
            ];
            for job in &mut jobs {
                assert_eq!(solve(job), engines::run(job, 0));
                match job {
                    Job::Span(d, _) => d[i] = i32::MIN,
                    Job::Rect(d, _) => d[i] = (-2, i32::MAX),
                    Job::Text(d, _) => d[i] = 255,
                    Job::Reach(_, _) => (),
                }
                assert_eq!(solve(job), engines::run(job, 0));
            }
        }
    }
}
