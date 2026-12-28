/* Ordered top-k after atomic score replacements. Plain CPython integers
   only. Tuples, built-in ints and the index have no reference cycles. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <limits.h>
#include <stdint.h>
#include <string.h>

typedef Py_ssize_t Id;
typedef struct {
    long long small;
    PyObject *wide;      /* NULL for values in signed long long range */
} Score;

typedef struct {
    Score score;
    PyObject *number;    /* cached exact integer for this ID, if emitted */
    unsigned char dirty;
} Item;

typedef struct {
    Id id;
    Score score;
} Change;

enum { FRONT, REBUILD, ORDER };

typedef struct {
    PyObject_HEAD
    Id n, k, capacity, used;
    int mode, busy;
    Id cutoff;
    Score floor;
    Item *items;
    Id *front, *work, *patch;
    PyObject *answer;
} Rank;

/* The returned wide pointer borrows the caller's exact integer. Saturated
   small fields still order a wide value and a non-extreme machine integer. */
static int decode(PyObject *v, Score *out) {
    if (!PyLong_CheckExact(v)) {
        PyErr_SetString(PyExc_TypeError, "scores must be plain integers");
        return -1;
    }
    int overflow = 0;
    long long x = PyLong_AsLongLongAndOverflow(v, &overflow);
    if (x == -1 && PyErr_Occurred()) return -1;
    out->small = overflow > 0 ? LLONG_MAX : overflow < 0 ? LLONG_MIN : x;
    out->wide = overflow ? v : NULL;
    return 0;
}

static inline int compare(Score a, Score b) {
    if (a.small != b.small) return a.small > b.small ? 1 : -1;
    if (a.wide == b.wide) return 0;
    if (!b.wide) return a.small == LLONG_MAX ? 1 : -1;
    if (!a.wide) return b.small == LLONG_MAX ? -1 : 1;
    /* Both are exact builtins, so no user comparison can run here. */
    if (PyObject_RichCompareBool(a.wide, b.wide, Py_EQ)) return 0;
    return PyObject_RichCompareBool(a.wide, b.wide, Py_GT) ? 1 : -1;
}

static inline int better(const Rank *r, Id a, Id b) {
    int c = compare(r->items[a].score, r->items[b].score);
    return c ? c > 0 : a < b;
}

static inline int tracked(const Rank *r, Id id, Score value) {
    if (r->cutoff < 0) return 1;
    int c = compare(value, r->floor);
    return c ? c > 0 : id <= r->cutoff;
}

/* Drop the saved score only after reserving the replacement reference.
   The old boundary ID may itself move out of the tracked range. */
static void set_cutoff(Rank *r, Id id) {
    Score next = {0, NULL};
    if (id >= 0) next = r->items[id].score;
    Py_XINCREF(next.wide);
    Py_XDECREF(r->floor.wide);
    r->floor = next;
    r->cutoff = id;
}

/* Sorting operates only on ID arrays. Already ordered spans need no
   copying after their halves are processed. Recursion depth is O(log n). */
static void sort_ids(const Rank *r, Id *v, Id n, Id *tmp) {
    if (n < 20) {
        for (Id i = 1; i < n; i++) {
            Id id = v[i], j = i;
            while (j && better(r, id, v[j - 1])) {
                v[j] = v[j - 1];
                --j;
            }
            v[j] = id;
        }
        return;
    }
    Id half = n / 2;
    sort_ids(r, v, half, tmp);
    sort_ids(r, v + half, n - half, tmp);
    if (better(r, v[half - 1], v[half])) return;
    Id a = 0, b = half;
    for (Id i = 0; i < n; i++) {
        tmp[i] = b == n || (a < half && better(r, v[a], v[b])) ? v[a++] : v[b++];
    }
    memcpy(v, tmp, (size_t)n * sizeof(Id));
}

/* The root is the worst member of the selected prefix. */
static void sink(const Rank *r, Id *ids, Id n, Id i, Id id) {
    while (i < n / 2) {
        Id child = 2 * i + 1;
        if (child + 1 < n && better(r, ids[child], ids[child + 1])) ++child;
        if (!better(r, id, ids[child])) break;
        ids[i] = ids[child];
        i = child;
    }
    ids[i] = id;
}

static void rebuild(Rank *r) {
    Id *ids = r->front, n = r->n, count = r->capacity;
    for (Id i = 0; i < count; i++) ids[i] = i;
    if (count < n) {
        for (Id i = count / 2; i > 0; --i) sink(r, ids, count, i - 1, ids[i - 1]);
        for (Id i = count; i < n; i++)
            if (better(r, i, ids[0])) sink(r, ids, count, 0, i);
    }
    sort_ids(r, ids, count, r->work);
    r->used = count;
    set_cutoff(r, count < n ? ids[count - 1] : -1);
}

/* Merge a sorted patch with the surviving part of the old prefix. All
   scores outside both sets are below the saved boundary. Tighten that
   boundary if the merged set no longer fits. If the old cut is too high
   to supply k winners, rebuild once from the updated table. */
static void refresh(Rank *r, Id removed, Id added) {
    Id count = r->used - removed + added;
    if (count < r->k) {
        rebuild(r);
        return;
    }
    if (!removed && !added) return;
    if (count > r->capacity) count = r->capacity;
    sort_ids(r, r->patch, added, r->work);
    Id left = 0, right = 0;
    for (Id j = 0; j < count; ++j) {
        while (left < r->used && r->items[r->front[left]].dirty) ++left;
        if (right < added && (left == r->used || better(r, r->patch[right], r->front[left])))
            r->work[j] = r->patch[right++];
        else
            r->work[j] = r->front[left++];
    }
    memcpy(r->front, r->work, (size_t)count * sizeof(Id));
    r->used = count;
    if (count == r->capacity && count < r->n) set_cutoff(r, r->front[count - 1]);
}

static PyObject *reply(Rank *r) {
    if (r->answer) {
        Id i = 0;
        while (i < r->k && PyTuple_GET_ITEM(r->answer, i) == r->items[r->front[i]].number) ++i;
        if (i == r->k) return Py_NewRef(r->answer);
    }
    PyObject *next = PyTuple_New(r->k);
    if (!next) return NULL;
    for (Id i = 0; i < r->k; i++) {
        Id id = r->front[i];
        Item *entry = r->items + id;
        if (!entry->number) {
            entry->number = PyLong_FromSsize_t(id);
            if (!entry->number) {
                Py_DECREF(next);
                return NULL;
            }
        }
        PyTuple_SET_ITEM(next, i, Py_NewRef(entry->number));
    }
    Py_XSETREF(r->answer, next);
    return Py_NewRef(next);
}

/* A duplicate is reported after per-field checks to match the Python
   API's error order. No score changes during validation. */
static int validate(Rank *r, PyObject *batch, Change *changes) {
    Id n = PyTuple_GET_SIZE(batch), j = 0;
    int duplicate = 0;
    for (; j < n; ++j) {
        PyObject *pair = PyTuple_GET_ITEM(batch, j);
        if (!PyTuple_CheckExact(pair)) {
            PyErr_SetString(PyExc_TypeError, "each replacement must be a plain tuple");
            goto bad;
        }
        if (PyTuple_GET_SIZE(pair) != 2) {
            PyErr_SetString(PyExc_ValueError, "each replacement must contain an ID and a score");
            goto bad;
        }
        PyObject *id = PyTuple_GET_ITEM(pair, 0), *score = PyTuple_GET_ITEM(pair, 1);
        if (!PyLong_CheckExact(id) || !PyLong_CheckExact(score)) {
            PyErr_SetString(PyExc_TypeError, "IDs and scores must be plain integers");
            goto bad;
        }
        Id i = PyLong_AsSsize_t(id);
        if (i < 0 || i >= r->n) {
            PyErr_SetString(PyExc_ValueError, "ID outside the score table");
            goto bad;
        }
        if (decode(score, &changes[j].score) < 0) goto bad;
        changes[j].id = i;
        duplicate |= r->items[i].dirty;
        r->items[i].dirty = 1;
    }
    if (!duplicate) return 0;
    PyErr_SetString(PyExc_ValueError, "duplicate ID in one batch");
bad:
    while (j > 0) r->items[changes[--j].id].dirty = 0;
    return -1;
}

static PyObject *apply(PyObject *obj, PyObject *batch) {
    Rank *r = (Rank *)obj;
    if (!PyTuple_CheckExact(batch)) {
        PyErr_SetString(PyExc_TypeError, "updates must be a plain tuple");
        return NULL;
    }
    if (r->busy) {
        PyErr_SetString(PyExc_RuntimeError, "reentrant rank update");
        return NULL;
    }
    Id n = PyTuple_GET_SIZE(batch);
    if (!n && r->answer) return Py_NewRef(r->answer);
    Change local[32], *changes = local;
    if (n > 32) {
        if ((size_t)n > SIZE_MAX / sizeof(Change)) return PyErr_NoMemory();
        changes = PyMem_Malloc((size_t)n * sizeof(Change));
        if (!changes) return PyErr_NoMemory();
    }
    r->busy = 1;
    PyObject *answer = NULL;
    if (validate(r, batch, changes) < 0) goto done;
    Id removed = 0, added = 0, active = 0;
    int reset = !r->used || r->mode == REBUILD || (r->mode == FRONT && n > r->n / 4);
    for (Id j = 0; j < n; ++j) {
        Id id = changes[j].id;
        Item *it = r->items + id;
        Score old = it->score, next = changes[j].score;
        if (compare(old, next) == 0) {
            changes[j].id = -1;
            it->dirty = 0;
            continue;
        }
        if (!reset) {
            removed += tracked(r, id, old);
            if (tracked(r, id, next)) r->patch[added++] = id;
        }
        ++active;
        /* Keep old owned references in the undo log. */
        changes[j].score = old;
        Py_XINCREF(next.wide);
        it->score = next;
    }
    if (!r->used || active) {
        if (reset) rebuild(r);
        else refresh(r, removed, added);
    }
    if (!PyErr_Occurred()) {
        if (!reset && !removed && !added) answer = Py_NewRef(r->answer);
        else answer = reply(r);
    }
    for (Id j = 0; j < n; ++j) {
        Id id = changes[j].id;
        if (id < 0) continue;
        Item *it = r->items + id;
        it->dirty = 0;
        if (answer) {
            Py_XDECREF(changes[j].score.wide);
        } else {
            Py_XDECREF(it->score.wide);
            it->score = changes[j].score;
        }
    }
    if (!answer) {
        r->used = 0;
        set_cutoff(r, -1);
        Py_CLEAR(r->answer);
    }
done:
    r->busy = 0;
    if (changes != local) PyMem_Free(changes);
    return answer;
}

static void destroy(PyObject *obj) {
    Rank *r = (Rank *)obj;
    if (r->items) {
        for (Id i = 0; i < r->n; i++) {
            Py_XDECREF(r->items[i].number);
            Py_XDECREF(r->items[i].score.wide);
        }
    }
    PyMem_Free(r->items);
    PyMem_Free(r->front);
    PyMem_Free(r->work);
    PyMem_Free(r->patch);
    Py_XDECREF(r->floor.wide);
    Py_XDECREF(r->answer);
    PyObject_Del(obj);
}

static PyMethodDef rank_methods[] = {
    {"apply", apply, METH_O, "Apply an exact tuple of replacements and return ordered top IDs."},
    {NULL, NULL, 0, NULL}
};

static PyTypeObject RankType = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "speedups._fasttop.Ranking",
    .tp_basicsize = sizeof(Rank),
    .tp_dealloc = destroy,
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_methods = rank_methods
};

static PyObject *make(PyObject *module, PyObject *args) {
    (void)module;
    PyObject *initial, *count, *strategy = NULL;
    if (!PyArg_UnpackTuple(args, "make", 2, 3, &initial, &count, &strategy)) return NULL;
    if (!PyTuple_CheckExact(initial)) {
        PyErr_SetString(PyExc_TypeError, "initial must be a plain tuple");
        return NULL;
    }
    if (!PyLong_CheckExact(count)) {
        PyErr_SetString(PyExc_TypeError, "k must be a plain integer");
        return NULL;
    }
    Id n = PyTuple_GET_SIZE(initial), k = PyLong_AsSsize_t(count);
    if (k < 1 || k > n) {
        PyErr_SetString(PyExc_ValueError, "k must be between 1 and the number of scores");
        return NULL;
    }
    int mode = FRONT;
    if (strategy) {
        if (!PyUnicode_CheckExact(strategy)) {
            PyErr_SetString(PyExc_TypeError, "mode must be a plain string");
            return NULL;
        }
        if (PyUnicode_CompareWithASCIIString(strategy, "rebuild") == 0) mode = REBUILD;
        else if (PyUnicode_CompareWithASCIIString(strategy, "order") == 0) mode = ORDER;
        else if (PyUnicode_CompareWithASCIIString(strategy, "front") != 0) {
            PyErr_SetString(PyExc_ValueError, "expected front, rebuild, or order");
            return NULL;
        }
    }
    if ((size_t)n > SIZE_MAX / sizeof(Item)) return PyErr_NoMemory();
    Rank *r = PyObject_New(Rank, &RankType);
    if (!r) return NULL;
    r->n = n;
    r->k = k;
    r->mode = mode;
    r->busy = 0;
    r->used = 0;
    r->answer = NULL;
    r->cutoff = -1;
    r->floor = (Score){0, NULL};
    Id extra = k < 8 ? 8 : k > 64 ? 64 : k;
    r->capacity = mode == ORDER ? n : mode == REBUILD ? k :
                  n - k < extra ? n : k + extra;
    r->items = PyMem_Calloc((size_t)n, sizeof(Item));
    r->front = PyMem_Malloc((size_t)r->capacity * sizeof(Id));
    r->work = PyMem_Malloc((size_t)n * sizeof(Id));
    r->patch = mode == REBUILD ? NULL : PyMem_Malloc((size_t)n * sizeof(Id));
    if (!r->items || !r->front || !r->work || (!r->patch && mode != REBUILD)) {
        Py_DECREF(r);
        return PyErr_NoMemory();
    }
    for (Id i = 0; i < n; i++) {
        if (decode(PyTuple_GET_ITEM(initial, i), &r->items[i].score) < 0) {
            Py_DECREF(r);
            return NULL;
        }
        Py_XINCREF(r->items[i].score.wide);
    }
    return (PyObject *)r;
}

static PyMethodDef methods[] = {
    {"make", make, METH_VARARGS, "make(initial, k, mode='front', /) -> online ranking"},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fasttop",
    .m_doc = "Exact ranking on plain integer scores.",
    .m_size = -1,
    .m_methods = methods
};

PyMODINIT_FUNC PyInit__fasttop(void) {
    if (PyType_Ready(&RankType) < 0) return NULL;
    return PyModule_Create(&module);
}
