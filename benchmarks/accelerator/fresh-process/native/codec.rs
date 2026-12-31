//! A complete independent decoder for the SB01 single-batch format.
use std::fs::File;
use std::io::{self, Read};
use std::path::Path;

const MAX_BYTES: u64 = 3 * 1024 * 1024;
pub type RectRequest = (usize, usize, i32, i32);
pub type TextRequest = (usize, usize, Vec<u8>);
pub type Pair = (usize, usize);

#[derive(Debug, PartialEq)]
pub enum Job {
    Rect(Vec<(i32, i32)>, Vec<RectRequest>),
    Text(Vec<u8>, Vec<TextRequest>),
    Reach(Vec<Vec<usize>>, Vec<Pair>),
    Span(Vec<i32>, Vec<Pair>),
}

#[derive(Debug, PartialEq)]
pub enum Answers {
    Rect(Vec<(u32, i64)>),
    Text(Vec<u32>),
    Reach(Vec<bool>),
    Span(Vec<(i32, i32, i64)>),
}

impl Answers {
    pub fn pack(&self) -> Vec<u8> {
        match self {
            Self::Rect(rows) => {
                let mut out = Vec::with_capacity(rows.len() * 12);
                for &(count, sum) in rows {
                    out.extend(count.to_le_bytes());
                    out.extend(sum.to_le_bytes());
                }
                out
            }
            Self::Text(counts) => {
                let mut out = Vec::with_capacity(counts.len() * 4);
                for n in counts {
                    out.extend(n.to_le_bytes());
                }
                out
            }
            Self::Reach(bits) => bits.iter().map(|&x| u8::from(x)).collect(),
            Self::Span(rows) => {
                let mut out = Vec::with_capacity(rows.len() * 16);
                for &(min, max, sum) in rows {
                    out.extend(min.to_le_bytes());
                    out.extend(max.to_le_bytes());
                    out.extend(sum.to_le_bytes());
                }
                out
            }
        }
    }
}

struct Reader<'a>(&'a [u8]);
impl<'a> Reader<'a> {
    fn take(&mut self, n: usize) -> Result<&'a [u8], &'static str> {
        let (prefix, rest) = self.0.split_at_checked(n).ok_or("truncated batch")?;
        self.0 = rest;
        Ok(prefix)
    }
    fn int(&mut self) -> Result<i32, &'static str> {
        Ok(i32::from_le_bytes(self.take(4)?.try_into().unwrap()))
    }
    fn size(&mut self) -> Result<usize, &'static str> {
        Ok(u32::from_le_bytes(self.take(4)?.try_into().unwrap()) as usize)
    }
    fn vertex(&mut self, n: usize) -> Result<usize, &'static str> {
        let i = self.size()?;
        if i >= n {
            return Err("invalid vertex");
        }
        Ok(i)
    }
    fn interval(&mut self, n: usize) -> Result<Pair, &'static str> {
        let (a, b) = (self.size()?, self.size()?);
        if a > b || b > n {
            return Err("invalid interval");
        }
        Ok((a, b))
    }
}

pub fn decode(buf: &[u8]) -> Result<Job, &'static str> {
    let mut r = Reader(buf);
    if r.take(4)? != b"SB01" {
        return Err("invalid format");
    }
    let tag = r.take(4)?;
    let (n, q) = (r.size()?, r.size()?);
    if n > 131072 || q > 32768 {
        return Err("batch exceeds limits");
    }
    let job = match tag {
        b"RECT" => {
            let mut rows = Vec::with_capacity(n);
            for _ in 0..n {
                rows.push((r.int()?, r.int()?));
            }
            let mut qs = Vec::with_capacity(q);
            for _ in 0..q {
                let (l, h) = r.interval(n)?;
                qs.push((l, h, r.int()?, r.int()?));
            }
            Job::Rect(rows, qs)
        }
        b"TEXT" => {
            let data = r.take(n)?.to_vec();
            let mut qs = Vec::with_capacity(q);
            for _ in 0..q {
                let (l, h) = r.interval(n)?;
                let k = r.take(1)?[0] as usize;
                if !(1..=64).contains(&k) {
                    return Err("invalid pattern size");
                }
                qs.push((l, h, r.take(k)?.to_vec()));
            }
            Job::Text(data, qs)
        }
        b"PATH" => {
            if n > 8192 || q > 8192 {
                return Err("graph exceeds limits");
            }
            let mut edges = 49152;
            let mut graph = Vec::with_capacity(n);
            for _ in 0..n {
                let d = r.size()?;
                if d > edges {
                    return Err("too many edges");
                }
                edges -= d;
                let mut adj = Vec::with_capacity(d);
                for _ in 0..d {
                    adj.push(r.vertex(n)?);
                }
                graph.push(adj);
            }
            let mut qs = Vec::with_capacity(q);
            for _ in 0..q {
                qs.push((r.vertex(n)?, r.vertex(n)?));
            }
            Job::Reach(graph, qs)
        }
        b"SPAN" => {
            let mut values = Vec::with_capacity(n);
            for _ in 0..n {
                values.push(r.int()?);
            }
            let mut qs = Vec::with_capacity(q);
            for _ in 0..q {
                qs.push(r.interval(n)?);
            }
            Job::Span(values, qs)
        }
        _ => return Err("unknown operation"),
    };
    if !r.0.is_empty() {
        return Err("trailing bytes");
    }
    Ok(job)
}

pub fn read(path: &Path) -> io::Result<Job> {
    let file = File::open(path)?;
    let len = file.metadata()?.len();
    if len > MAX_BYTES {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "input too long"));
    }
    let mut buf = Vec::with_capacity(len as usize + 1);
    file.take(MAX_BYTES + 1).read_to_end(&mut buf)?;
    decode(&buf).map_err(|e| io::Error::new(io::ErrorKind::InvalidData, e))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample(tag: &[u8], data: &[u8], req: &[u8]) -> Vec<u8> {
        let one = 1u32.to_le_bytes();
        [b"SB01", tag, &one, &one, data, req].concat()
    }

    #[test]
    fn complete_or_reject() {
        let pair = [0, 0, 0, 0, 1, 0, 0, 0];
        let txt = sample(b"TEXT", &[255], &[0, 0, 0, 0, 1, 0, 0, 0, 1, 255]);
        let rect = sample(b"RECT", &[255; 8], &[pair, pair].concat());
        let path = sample(b"PATH", &[0; 4], &[0; 8]);
        let span = sample(b"SPAN", &[0; 4], &pair);
        assert_eq!(
            decode(&txt),
            Ok(Job::Text(vec![255], vec![(0, 1, vec![255])]))
        );
        assert_eq!(
            decode(&rect),
            Ok(Job::Rect(vec![(-1, -1)], vec![(0, 1, 0, 1)]))
        );
        assert_eq!(decode(&path), Ok(Job::Reach(vec![vec![]], vec![(0, 0)])));
        assert_eq!(decode(&span), Ok(Job::Span(vec![0], vec![(0, 1)])));
        for mut f in [txt, rect, path, span] {
            for i in 0..f.len() {
                assert!(decode(&f[..i]).is_err());
            }
            f.push(0);
            assert!(decode(&f).is_err());
        }
    }

    #[test]
    fn invalid_inputs() {
        for invalid in [
            sample(b"PATH", &[255; 4], &[0; 8]),
            sample(b"PATH", &[0; 4], &[1; 8]),
            sample(b"SPAN", &[0; 4], &[2; 8]),
            sample(b"TEXT", &[0], &[0; 9]),
            sample(b"RECT", &[0; 8], &[1; 16]),
            sample(b"MISS", &[], &[]),
        ] {
            assert!(decode(&invalid).is_err());
        }
    }

    #[test]
    fn output() {
        assert_eq!(Answers::Reach(vec![true, false]).pack(), vec![1, 0]);
        assert_eq!(
            Answers::Span(vec![(-1, 0, 0)]).pack(),
            [&[255; 4][..], &[0; 12]].concat()
        );
        assert_eq!(
            Answers::Rect(vec![(1, -1)]).pack(),
            [&[1, 0, 0, 0][..], &[255; 8]].concat()
        );
        assert_eq!(Answers::Text(vec![256]).pack(), vec![0, 1, 0, 0]);
    }
}
