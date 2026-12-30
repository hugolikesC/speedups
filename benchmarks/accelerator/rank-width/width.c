/* Stable projection and callback ranking based on frontier.c. Wide requests
   use stable integer passes from rankruns.c or a merge adapted from
   rankbuckets.c. A short prefix can still use the original bounded heap. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>

typedef Py_ssize_t Size;
typedef struct {
    PyObject *fn;                  /* NULL selects a tuple field */
    Size index;
    PyTypeObject *seen;
    int numeric;                   /* all observed keys fit signed 64 bits */
} Source;

typedef struct {
    PyObject *key;                 /* one owned reference */
    Size index;                    /* input position, also the final tie key */
    uint64_t number;
} Entry;

typedef struct {
    Size *items;                   /* positions tied with the current cutoff */
    Size used, capacity;
} Extra;

static int source(Source *s, PyObject *arg) {
    if (PyLong_CheckExact(arg)) {
        s->index = PyNumber_AsSsize_t(arg, NULL);
        if (s->index < 0) {
            if (!PyErr_Occurred())
                PyErr_SetString(PyExc_ValueError, "field index must be nonnegative");
            return -1;
        }
    } else if (PyCallable_Check(arg)) {
        s->fn = arg;
    } else {
        PyErr_SetString(PyExc_TypeError, "expected a key function or a plain int field index");
        return -1;
    }
    return 0;
}

static inline int read_key(Source *s, PyObject *rows, Size pos, Entry *entry) {
    PyObject *row = PyTuple_GET_ITEM(rows, pos), *key;
    if (s->fn) {
        key = PyObject_CallOneArg(s->fn, row);
        if (!key) return -1;
    } else {
        if (!PyTuple_CheckExact(row)) {
            PyErr_SetString(PyExc_TypeError, "field projection requires a plain tuple row");
            return -1;
        }
        if (s->index >= PyTuple_GET_SIZE(row)) {
            PyErr_SetString(PyExc_IndexError, "field index out of range");
            return -1;
        }
        key = Py_NewRef(PyTuple_GET_ITEM(row, s->index));
    }
    if (Py_TYPE(key) != s->seen) {
        if (s->seen || (!PyLong_CheckExact(key) && !PyBytes_CheckExact(key) &&
                        !PyUnicode_CheckExact(key))) {
            Py_DECREF(key);
            PyErr_SetString(PyExc_TypeError, "each key needs one exact type among int, str and bytes");
            return -1;
        }
        s->seen = Py_TYPE(key);
        s->numeric = PyLong_CheckExact(key);
    }
    uint64_t value = 0;
    if (s->numeric) {
        int overflow;
        long long v = PyLong_AsLongLongAndOverflow(key, &overflow);
        if (v == -1 && PyErr_Occurred()) {
            Py_DECREF(key);
            return -1;
        }
        /* Retain the original keys. A later overflow can use exact Python
           comparisons without calling earlier projections a second time. */
        if (overflow) s->numeric = 0;
        else value = (uint64_t)v ^ (UINT64_C(1) << 63);
    }
    *entry = (Entry){key, pos, value};
    return 0;
}

/* Return -1, 0 or 1, reserving -2 for an exception. */
static inline int compare(Entry a, Entry b, int numeric) {
    if (numeric)
        return (a.number > b.number) - (a.number < b.number);
    if (a.key == b.key) return 0;
    if (PyUnicode_CheckExact(a.key)) {
        int cmp = PyUnicode_Compare(a.key, b.key);
        if (cmp == -1 && PyErr_Occurred()) return -2;
        return (cmp > 0) - (cmp < 0);
    }
    if (PyBytes_CheckExact(a.key)) {
        Size x = PyBytes_GET_SIZE(a.key), y = PyBytes_GET_SIZE(b.key);
        int cmp = memcmp(PyBytes_AS_STRING(a.key), PyBytes_AS_STRING(b.key),
                         (size_t)(x < y ? x : y));
        if (cmp) return (cmp > 0) - (cmp < 0);
        return (x > y) - (x < y);
    }
    int greater = PyObject_RichCompareBool(a.key, b.key, Py_GT);
    if (greater) return greater < 0 ? -2 : 1;
    int eq = PyObject_RichCompareBool(a.key, b.key, Py_EQ);
    return eq < 0 ? -2 : eq - 1;
}

static inline int before(Entry a, Entry b, int numeric) {
    int cmp = compare(a, b, numeric);
    if (cmp == -2) return -1;
    return cmp ? cmp < 0 : a.index < b.index;
}

static inline void exchange(Entry *a, Entry *b) {
    Entry temp = *a;
    *a = *b;
    *b = temp;
}

/* Even on failure each entry still owns exactly one key. */
static int sink(Entry *v, Size n, Size i, int numeric) {
    while (i < n / 2) {
        Size child = 2 * i + 1;
        if (child + 1 < n) {
            int right = before(v[child], v[child + 1], numeric);
            if (right < 0) return -1;
            child += right;
        }
        int move = before(v[i], v[child], numeric);
        if (move <= 0) return move;
        exchange(v + i, v + child);
        i = child;
    }
    return 0;
}

static int heapify(Entry *v, Size n, int numeric) {
    for (Size i = n / 2; i; --i) {
        if (!(i & 4095) && PyErr_CheckSignals() < 0) return -1;
        if (sink(v, n, i - 1, numeric) < 0) return -1;
    }
    return 0;
}

/* Only for groups still in encounter order. Equal keys stay in that order. */
static int radix(Entry *v, Size n) {
    uint64_t low = v[0].number, high = low;
    int ordered = 1;
    for (Size i = 1; i < n; ++i) {
        uint64_t x = v[i].number;
        if (x < low) low = x;
        if (x > high) high = x;
        ordered &= v[i - 1].number <= x;
    }
    if (ordered) return 0;
    Entry *work = PyMem_Malloc((size_t)n * sizeof(*work));
    if (!work) {
        PyErr_NoMemory();
        return -1;
    }
    Entry *in = v, *out = work;
    uint64_t span = high - low;
    for (unsigned shift = 0; span; span >>= 8, shift += 8) {
        /* Between passes v always contains one complete permutation. */
        if (n >= 4096 && PyErr_CheckSignals() < 0) {
            PyMem_Free(work);
            return -1;
        }
        Size offsets[256] = {0};
        for (Size i = 0; i < n; ++i)
            ++offsets[((in[i].number - low) >> shift) & 255];
        Size start = 0;
        for (int d = 0; d < 256; ++d) {
            Size length = offsets[d];
            offsets[d] = start;
            start += length;
        }
        for (Size i = 0; i < n; ++i) {
            unsigned digit = (unsigned)((in[i].number - low) >> shift) & 255;
            out[offsets[digit]++] = in[i];
        }
        Entry *swap = in;
        in = out;
        out = swap;
    }
    if (in != v) memcpy(v, in, (size_t)n * sizeof(*v));
    PyMem_Free(work);
    return 0;
}

/* Ties in a merge must favor the left side. Both input halves keep their
   owned references until the whole merge succeeds, even on a signal. */
static int merge(Entry *v, Entry *work, Size n, int numeric) {
    if (n <= 16) {
        for (Size i = 1; i < n; ++i) {
            Size j = i;
            while (j) {
                int cmp = compare(v[i], v[j - 1], numeric);
                if (cmp == -2) return -1;
                if (cmp >= 0) break;
                --j;
            }
            if (i != j) {
                Entry item = v[i];
                memmove(v + j + 1, v + j, (size_t)(i - j) * sizeof(*v));
                v[j] = item;
            }
        }
        return 0;
    }
    if (n >= 4096 && PyErr_CheckSignals() < 0) return -1;
    Size mid = n / 2;
    if (merge(v, work, mid, numeric) < 0 ||
        merge(v + mid, work, n - mid, numeric) < 0) return -1;
    int cmp = compare(v[mid], v[mid - 1], numeric);
    if (cmp == -2) return -1;
    if (cmp >= 0) return 0;  /* already one ordered run */
    Size left = 0, right = mid, used = 0;
    while (left < mid && right < n) {
        cmp = compare(v[right], v[left], numeric);
        if (cmp == -2) return -1;
        work[used++] = cmp < 0 ? v[right++] : v[left++];
    }
    /* A remaining right suffix is already in place. */
    if (left < mid) {
        memcpy(work + used, v + left, (size_t)(mid - left) * sizeof(*v));
        used += mid - left;
    }
    memcpy(v, work, (size_t)used * sizeof(*v));
    return 0;
}

static int ordered(Entry *v, Size n, int numeric, int heap) {
    if (n < 2) return 0;
    if (!heap) {
        if (numeric && n >= 128) return radix(v, n);
        if (n <= 16) return merge(v, NULL, n, numeric);
        /* Monotone data, including a single tie, needs no scratch space.
           Reverse only strictly decreasing input to preserve stable ties. */
        int cmp = compare(v[0], v[1], numeric);
        if (cmp == -2) return -1;
        int descending = cmp > 0;
        Size run = 2;
        while (run < n) {
            if (!(run & 4095) && PyErr_CheckSignals() < 0) return -1;
            cmp = compare(v[run - 1], v[run], numeric);
            if (cmp == -2) return -1;
            if ((cmp > 0) != descending) break;
            ++run;
        }
        if (run == n) {
            if (descending)
                for (Size i = 0; i < n / 2; ++i) exchange(v + i, v + n - 1 - i);
            return 0;
        }
        Entry *work = PyMem_Malloc((size_t)n * sizeof(*work));
        if (!work) {
            PyErr_NoMemory();
            return -1;
        }
        int status = merge(v, work, n, numeric);
        PyMem_Free(work);
        return status;
    }
    while (n > 1) {
        if (!(n & 4095) && PyErr_CheckSignals() < 0) return -1;
        exchange(v, v + --n);
        if (sink(v, n, 0, numeric) < 0) return -1;
    }
    return 0;
}

static int remember(Extra *x, Size pos) {
    if (x->used == x->capacity) {
        if ((size_t)x->capacity > (size_t)PY_SSIZE_T_MAX / (2 * sizeof(Size))) {
            PyErr_NoMemory();
            return -1;
        }
        Size cap = x->capacity ? 2 * x->capacity : 16;
        Size *fresh = PyMem_Realloc(x->items, (size_t)cap * sizeof(Size));
        if (!fresh) {
            PyErr_NoMemory();
            return -1;
        }
        x->capacity = cap;
        x->items = fresh;
    }
    x->items[x->used++] = pos;
    return 0;
}

/* The root holds the worst of k retained rows. All other possible answers
   are exactly the extra positions equal to its primary key. */
static int narrow(PyObject *rows, Source *src, Entry *v, Size k, Extra *extra) {
    if (heapify(v, k, src->numeric) < 0) return -1;
    for (Size i = k; i < PyTuple_GET_SIZE(rows); ++i) {
        if (!(i & 4095) && PyErr_CheckSignals() < 0) return -1;
        Entry row;
        if (read_key(src, rows, i, &row) < 0) return -1;
        int cmp = compare(row, v[0], src->numeric);
        if (cmp >= 0) {
            Py_DECREF(row.key);
            if (!cmp && remember(extra, i) < 0) return -1;
            continue;
        }
        if (cmp == -2) {
            Py_DECREF(row.key);
            return -1;
        }
        exchange(&row, v);
        int status = sink(v, k, 0, src->numeric);
        if (!status) {
            int boundary = compare(row, v[0], src->numeric);
            if (boundary == -2) status = -1;
            else if (boundary == 0) status = remember(extra, row.index);
            else extra->used = 0;
        }
        Py_DECREF(row.key);
        if (status < 0) return -1;
    }
    return 0;
}

/* Rows tied at the cutoff all need secondary keys. A short remainder
   can keep only its best entries, even if the primary sort included
   the entire group. Unused positions retain their owned primary keys. */
static int refine(PyObject *rows, Source *src, Entry *v, Size n, Size take,
                  const Extra *extra) {
    Size kept = take <= n / 8 ? take : n;
    /* Disjoint positions bound the sum by the original row count. */
    Size total = n + (extra ? extra->used : 0);
    for (Size i = 0; i < kept; ++i) {
        if ((i & 4095) == 4095 && PyErr_CheckSignals() < 0) return -1;
        Entry row;
        if (read_key(src, rows, v[i].index, &row) < 0) return -1;
        Py_DECREF(v[i].key);
        v[i] = row;
    }
    if (kept == total) return ordered(v, kept, src->numeric, 0);
    if (heapify(v, kept, src->numeric) < 0) return -1;
    for (Size i = kept; i < total; ++i) {
        if ((i & 4095) == 4095 && PyErr_CheckSignals() < 0) return -1;
        Size pos = i < n ? v[i].index : extra->items[i - n];
        Entry row;
        if (read_key(src, rows, pos, &row) < 0) return -1;
        int better = before(row, v[0], src->numeric);
        if (better > 0) exchange(&row, v);
        Py_DECREF(row.key);
        if (better < 0 || (better && sink(v, kept, 0, src->numeric) < 0)) return -1;
    }
    return ordered(v, kept, src->numeric, 1);
}

static PyObject *kernel(PyObject *rows, Source *first, Source *second, Size k) {
    Size n = PyTuple_GET_SIZE(rows);
    /* All wide requests preserve encounter order until the stable sort.
       The first key determines the type. An integer overflow at any
       position switches to exact comparisons with no new callbacks. */
    Size keep = k <= 64 && k <= n / 4 ? k : n;
    if ((size_t)keep > (size_t)PY_SSIZE_T_MAX / sizeof(Entry))
        return PyErr_NoMemory();
    Entry *v = PyMem_Malloc((size_t)keep * sizeof(Entry));
    if (!v) return PyErr_NoMemory();
    Size used = 0;
    Extra extra = {NULL, 0, 0};
    PyObject *answer = NULL;
    for (; used < keep; ++used) {
        if (!(used & 4095) && PyErr_CheckSignals() < 0) goto done;
        if (read_key(first, rows, used, v + used) < 0) goto done;
    }
    if (keep < n && narrow(rows, first, v, keep, &extra) < 0) goto done;
    if (ordered(v, keep, first->numeric, keep < n) < 0) goto done;
    for (Size i = 0; i < k; ) {
        if (!(i & 4095) && PyErr_CheckSignals() < 0) goto done;
        Size j = i + 1;
        while (j < keep) {
            if (!(j & 4095) && PyErr_CheckSignals() < 0) goto done;
            int cmp = compare(v[i], v[j], first->numeric);
            if (cmp == -2) goto done;
            if (cmp != 0) break;
            ++j;
        }
        const Extra *additional = j == keep ? &extra : NULL;
        if (j - i > 1 || (additional && additional->used)) {
            if (refine(rows, second, v + i, j - i, k - i, additional) < 0) goto done;
        }
        i = j;
    }
    if (n >= 4096 && PyErr_CheckSignals() < 0) goto done;
    answer = PyTuple_New(k);
    if (answer)
        for (Size i = 0; i < k; ++i)
            PyTuple_SET_ITEM(answer, i, Py_NewRef(PyTuple_GET_ITEM(rows, v[i].index)));
done:
    while (used) {
        --used;
        Py_DECREF(v[used].key);
    }
    PyMem_Free(extra.items);
    PyMem_Free(v);
    return answer;
}

static PyObject *rank(PyObject *self, PyObject *args, PyObject *kw) {
    (void)self;
    static char *names[] = {"rows", "primary", "secondary", "limit", NULL};
    PyObject *rows, *primary, *secondary, *limit = Py_None;
    if (!PyArg_ParseTupleAndKeywords(args, kw, "OOO|O:rank", names,
                                     &rows, &primary, &secondary, &limit))
        return NULL;
    if (!PyTuple_CheckExact(rows)) {
        PyErr_SetString(PyExc_TypeError, "rows must be a plain tuple");
        return NULL;
    }
    Source first = {0}, second = {0};
    if (source(&first, primary) < 0 || source(&second, secondary) < 0) return NULL;
    Size n = PyTuple_GET_SIZE(rows), k = n;
    if (limit != Py_None) {
        if (!PyLong_CheckExact(limit)) {
            PyErr_SetString(PyExc_TypeError, "limit must be a plain integer or None");
            return NULL;
        }
        k = PyNumber_AsSsize_t(limit, NULL);
        if (k < 0) {
            if (!PyErr_Occurred()) PyErr_SetString(PyExc_ValueError, "limit must be nonnegative");
            return NULL;
        }
        if (k > n) k = n;
    }
    if (!k || n <= 1) return PyTuple_GetSlice(rows, 0, k);
    if (Py_EnterRecursiveCall(" in rank")) return NULL;
    Py_INCREF(rows);
    Py_INCREF(primary);
    Py_INCREF(secondary);
    PyObject *result = kernel(rows, &first, &second, k);
    Py_DECREF(secondary);
    Py_DECREF(primary);
    Py_DECREF(rows);
    Py_LeaveRecursiveCall();
    return result;
}

PyDoc_STRVAR(rank_doc,
"rank($module, /, rows, primary, secondary, limit=None)\n"
"--\n\n"
"Stable ascending tuple of original rows. Each key can be a pure function or\n"
"a nonnegative field index for tuple rows. Ties retain original order.");

static PyMethodDef methods[] = {
    {"rank", (PyCFunction)(void (*)(void))rank, METH_VARARGS | METH_KEYWORDS, rank_doc},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_width", NULL, 0, methods, NULL, NULL, NULL, NULL
};

PyMODINIT_FUNC PyInit__width(void) {
    return PyModule_Create(&module);
}
