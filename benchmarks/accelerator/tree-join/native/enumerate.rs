//! Reference control. Build children-first hash indexes and stream each complete
//! match. Discard a row when a required child has no possible completion.
//! Never run ENUM on unrestricted fanout. This method deliberately pays for
//! every match. It is absent from the normal query path.
use super::engines::{Answer, Edge, Table};
use std::collections::{BTreeMap, HashMap};

type Index = HashMap<i32, Vec<usize>>;

struct Join<'a> {
    tables: &'a [Table],
    edges: &'a [Edge],
    index: Vec<Index>,
}

impl Join<'_> {
    #[inline]
    fn visit(&self, id: usize, rows: &mut [usize; 12], product: i128, result: &mut (u128, i128)) {
        let (parent, a, _) = self.edges[id - 1];
        let key = self.tables[parent][rows[parent]][a];
        let choices = &self.index[id][&key];
        if id + 1 == self.tables.len() {
            for &r in choices {
                result.0 += 1;
                result.1 += product * self.tables[id][r][0] as i128;
            }
            return;
        }
        for &r in choices {
            rows[id] = r;
            self.visit(
                id + 1,
                rows,
                product * self.tables[id][r][0] as i128,
                result,
            );
        }
    }
}

pub fn solve(tables: &[Table], edges: &[Edge], group: usize) -> Answer {
    let mut join = Join {
        tables,
        edges,
        index: vec![Index::new(); tables.len()],
    };
    let mut children = vec![Vec::new(); tables.len()];
    for (i, &(p, a, _)) in edges.iter().enumerate() {
        children[p].push((i + 1, a));
    }
    for c in (1..tables.len()).rev() {
        let (_, _, b) = edges[c - 1];
        join.index[c].reserve(tables[c].len());
        for (r, row) in tables[c].iter().enumerate() {
            if children[c]
                .iter()
                .all(|&(j, a)| join.index[j].contains_key(&row[a]))
            {
                join.index[c].entry(row[b]).or_default().push(r);
            }
        }
        if join.index[c].is_empty() {
            return vec![];
        }
    }
    let mut result = BTreeMap::new();
    let mut path = [0; 12];
    for (id, row) in tables[0].iter().enumerate() {
        if !children[0]
            .iter()
            .all(|&(j, a)| join.index[j].contains_key(&row[a]))
        {
            continue;
        }
        let pair = result.entry(row[group]).or_insert((0u128, 0i128));
        if tables.len() == 1 {
            pair.0 += 1;
            pair.1 += row[0] as i128;
        } else {
            path[0] = id;
            join.visit(1, &mut path, row[0] as i128, pair);
        }
    }
    result.into_iter().map(|(k, (n, v))| (k, n, v)).collect()
}
