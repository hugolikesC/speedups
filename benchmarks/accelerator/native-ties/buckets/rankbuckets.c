/* First-call stable two-key ordering. Standard GIL CPython, public API only. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>

typedef Py_ssize_t Size;
typedef struct {
    PyObject *key;  /* owned */
    Size row;       /* primary group tail, or individual secondary row */
    long value;     /* temporary exact machine integer for sorting */
} Item;

static void drop(Item *v, Size n) {
    while (n) Py_DECREF(v[--n].key);
}

static PyObject *read_key(PyObject *fn, PyObject *row, PyTypeObject **seen) {
    PyObject *k = PyObject_CallOneArg(fn, row);
    if (!k) return NULL;
    if (Py_TYPE(k) == *seen) return k;
    if (!*seen && (PyLong_CheckExact(k) || PyUnicode_CheckExact(k) ||
                   PyBytes_CheckExact(k))) {
        *seen = Py_TYPE(k);
        return k;
    }
    Py_DECREF(k);
    PyErr_SetString(PyExc_TypeError, "each key must return one exact type among int, str and bytes");
    return NULL;
}

/* A group is a circular chain of row positions, in encounter order.
   Just the tail suffices to append in constant time and recover the head. */
static void append(Item *group, Size *next, Size i) {
    next[i] = next[group->row];
    next[group->row] = i;
    group->row = i;
}

/* Keep the smallest cap entries in order. Equal primary keys extend the
   retained chain. Equal secondary keys occupy separate slots in input order.
   Every exit consumes the key. cap is positive and at most 64. */
static int offer(Item *v, Size *count, Size cap, PyObject *key, Size row, Size *next) {
    Size n = *count, lo = 0, hi = n;
    if (n == cap) {
        int before = PyObject_RichCompareBool(key, v[n-1].key, Py_LT);
        if (before < 0) goto error;
        if (!before) {
            if (next) {
                int equal = PyObject_RichCompareBool(key, v[n-1].key, Py_EQ);
                if (equal < 0) goto error;
                if (equal) append(&v[n-1], next, row);
            }
            Py_DECREF(key);
            return 0;
        }
        hi--;
    }
    while (lo < hi) {
        Size mid = lo + (hi - lo) / 2;
        int before = PyObject_RichCompareBool(key, v[mid].key, Py_LT);
        if (before < 0) goto error;
        if (before) hi = mid;
        else lo = mid + 1;
    }
    if (next && lo) {
        int equal = PyObject_RichCompareBool(key, v[lo-1].key, Py_EQ);
        if (equal < 0) goto error;
        if (equal) {
            append(&v[lo-1], next, row);
            Py_DECREF(key);
            return 0;
        }
    }
    if (n == cap) Py_DECREF(v[--n].key);
    if (n > lo) memmove(v + lo + 1, v + lo, (size_t)(n - lo) * sizeof(*v));
    if (next) next[row] = row;
    v[lo] = (Item){key, row, 0};
    *count = n + 1;
    return 0;
error:
    Py_DECREF(key);
    return -1;
}

/* A bounded open-addressed index. After a long probe chain, defer all
   remaining equality work to a stable sort and a linear splice pass. */
static int partition(PyObject *rows, PyObject *primary, Item *v, Size *ng,
                     Size *next, Size keep, int small, int *fallback) {
    Size n = PyTuple_GET_SIZE(rows);
    PyTypeObject *type = NULL;
    Size *table = NULL;
    size_t mask = 0;
    if (!small) {
        size_t width = 1;
        while (width < (size_t)n * 2) width *= 2;
        table = PyMem_Calloc(width, sizeof(*table));
        if (!table) {
            PyErr_NoMemory();
            return -1;
        }
        mask = width - 1;
    }
    for (Size i = 0; i < n; ++i) {
        if (!(i & 4095) && PyErr_CheckSignals() < 0) goto error;
        PyObject *key = read_key(primary, PyTuple_GET_ITEM(rows, i), &type);
        if (!key) goto error;
        if (small) {
            if (offer(v, ng, keep, key, i, next) < 0) goto error;
            continue;
        }
        if (*ng && key == v[*ng - 1].key) {
            append(v + *ng - 1, next, i);
            Py_DECREF(key);
            continue;
        }
        Item *found = NULL;
        if (!*fallback) {
            Py_hash_t hash = PyObject_Hash(key);
            if (hash == -1) {
                Py_DECREF(key);
                goto error;
            }
            size_t step = (size_t)hash, pos = step & mask;
            for (int probes = 0; ; ++probes) {
                if (!table[pos]) {
                    table[pos] = *ng + 1;
                    break;
                }
                Item *g = v + table[pos] - 1;
                int eq = PyObject_RichCompareBool(g->key, key, Py_EQ);
                if (eq < 0) {
                    Py_DECREF(key);
                    goto error;
                }
                if (eq) {
                    found = g;
                    break;
                }
                if (probes == 47) {
                    *fallback = 1;
                    break;
                }
                step >>= 5;
                pos = (5 * pos + 1 + step) & mask;
            }
        }
        if (found) {
            append(found, next, i);
            Py_DECREF(key);
        } else {
            next[i] = i;
            v[(*ng)++] = (Item){key, i, 0};
        }
    }
    PyMem_Free(table);
    return 0;
error:
    PyMem_Free(table);
    return -1;
}

static inline int less(const Item *a, const Item *b, int ints) {
    if (ints) return a->value < b->value;
    return PyObject_RichCompareBool(a->key, b->key, Py_LT);
}

/* A failed comparison must leave each key owned exactly once. Merge into
   temporary storage, copying back only when a complete merge succeeded. */
static int sort_part(Item *v, Item *tmp, Size n, int ints) {
    if (n <= 12) {
        for (Size i = 1; i < n; ++i) {
            Size j = i;
            while (j) {
                int lt = less(v + i, v + j - 1, ints);
                if (lt < 0) return -1;
                if (!lt) break;
                --j;
            }
            if (j != i) {
                Item t = v[i];
                memmove(v + j + 1, v + j, (size_t)(i - j) * sizeof(*v));
                v[j] = t;
            }
        }
        return 0;
    }
    Size mid = n / 2;
    if (sort_part(v, tmp, mid, ints) < 0 ||
        sort_part(v + mid, tmp, n - mid, ints) < 0) return -1;
    int unordered = less(v + mid, v + mid - 1, ints);
    if (unordered <= 0) return unordered;
    Size a = 0, b = mid, k = 0;
    while (a < mid && b < n) {
        int lt = less(v + b, v + a, ints);
        if (lt < 0) return -1;
        tmp[k++] = lt ? v[b++] : v[a++];
    }
    while (a < mid) tmp[k++] = v[a++];
    /* A remaining right suffix already sits in its final position. */
    memcpy(v, tmp, (size_t)k * sizeof(*v));
    return 0;
}

static int order(Item *v, Size n) {
    if (n <= 12) return sort_part(v, NULL, n, 0);
    int ints = PyLong_CheckExact(v[0].key);
    if (ints) {
        for (Size i = 0; i < n; ++i) {
            int overflow;
            v[i].value = PyLong_AsLongAndOverflow(v[i].key, &overflow);
            if (overflow) {
                ints = 0;
                break;
            }
        }
        if (PyErr_Occurred()) return -1;
    }
    Item *tmp = PyMem_Malloc((size_t)n * sizeof(*tmp));
    if (!tmp) {
        PyErr_NoMemory();
        return -1;
    }
    int rc = sort_part(v, tmp, n, ints);
    PyMem_Free(tmp);
    return rc;
}

static int use_frontier(Size take, Size n) {
    return n <= 12 || (take <= 64 && take <= n / 8) || take == 1;
}

/* Read secondary keys only for non-singleton groups touching the answer.
   The last group may need all keys even if it contributes just one row. */
static Size refine(PyObject *rows, PyObject *secondary, PyTypeObject **type,
                   Size tail, const Size *next, Size request, PyObject **out) {
    Size first = next[tail];
    if (first == tail) {
        out[0] = PyTuple_GET_ITEM(rows, first);
        return 1;
    }
    Size m = 1;
    if (request > 1) {
        for (Size i = first; i != tail; i = next[i]) ++m;
    }
    Size take = request < m ? request : m;
    int small = use_frontier(take, m);
    Size cap = small ? take : m;
    Item local[12];
    Item *v = cap <= 12 ? local : PyMem_Malloc((size_t)cap * sizeof(*v));
    if (!v) {
        PyErr_NoMemory();
        return -1;
    }
    Size count = 0, result = -1;
    for (Size i = first; ; i = next[i]) {
        if (!(i & 4095) && PyErr_CheckSignals() < 0) goto done;
        PyObject *key = read_key(secondary, PyTuple_GET_ITEM(rows, i), type);
        if (!key) goto done;
        if (small) {
            if (offer(v, &count, cap, key, i, NULL) < 0) goto done;
        } else {
            v[count++] = (Item){key, i, 0};
        }
        if (i == tail) break;
    }
    if (!small && order(v, count) < 0) goto done;
    for (Size i = 0; i < take; ++i) out[i] = PyTuple_GET_ITEM(rows, v[i].row);
    result = take;
done:
    drop(v, count);
    if (v != local) PyMem_Free(v);
    return result;
}

static PyObject *kernel(PyObject *rows, PyObject *primary,
                        PyObject *secondary, Size take) {
    Size n = PyTuple_GET_SIZE(rows);
    if ((size_t)n > SIZE_MAX / (4 * sizeof(Item))) return PyErr_NoMemory();
    int small = use_frontier(take, n), fallback = 0;
    Size ng = 0, written = 0;
    Size *next = PyMem_Malloc((size_t)n * sizeof(*next));
    Item *v = PyMem_Malloc((size_t)(small ? take : n) * sizeof(*v));
    PyObject **out = PyMem_Malloc((size_t)take * sizeof(*out));
    PyObject *answer = NULL;
    PyTypeObject *type = NULL;
    if (!next || !v || !out) {
        PyErr_NoMemory();
        goto done;
    }
    if (partition(rows, primary, v, &ng, next, take, small, &fallback) < 0) goto done;
    if (!small && order(v, ng) < 0) goto done;
    for (Size i = 0; i < ng && written < take; ++i) {
        if (!(i & 4095) && PyErr_CheckSignals() < 0) goto done;
        Size tail = v[i].row;
        if (fallback) {
            /* Equal keys already grouped before fallback precede every
               later row of that key. The stable sort preserves this order. */
            while (i + 1 < ng) {
                int eq = PyObject_RichCompareBool(v[i].key, v[i+1].key, Py_EQ);
                if (eq < 0) goto done;
                if (!eq) break;
                Size later = v[++i].row;
                Size first = next[tail];
                next[tail] = next[later];
                next[later] = first;
                tail = later;
            }
        }
        Size got = refine(rows, secondary, &type, tail, next, take - written, out + written);
        if (got < 0) goto done;
        written += got;
    }
    if (written != take) {
        PyErr_SetString(PyExc_SystemError, "incomplete rank result");
        goto done;
    }
    /* All borrowed row references still belong to the immutable input. */
    answer = PyTuple_New(take);
    if (answer) {
        for (Size i = 0; i < take; ++i) PyTuple_SET_ITEM(answer, i, Py_NewRef(out[i]));
    }
done:
    drop(v, ng);
    PyMem_Free(v);
    PyMem_Free(next);
    PyMem_Free(out);
    return answer;
}

static PyObject *rank(PyObject *self, PyObject *args, PyObject *kw) {
    (void)self;
    static char *names[] = {"rows", "primary", "secondary", "limit", NULL};
    PyObject *rows, *primary, *secondary, *limit = Py_None;
    if (!PyArg_ParseTupleAndKeywords(args, kw, "OOO|O:rank", names,
                                    &rows, &primary, &secondary, &limit)) return NULL;
    if (!PyTuple_CheckExact(rows)) {
        PyErr_SetString(PyExc_TypeError, "rows must be an exact tuple");
        return NULL;
    }
    if (!PyCallable_Check(primary) || !PyCallable_Check(secondary)) {
        PyErr_SetString(PyExc_TypeError, "both keys must be callable");
        return NULL;
    }
    Size n = PyTuple_GET_SIZE(rows), take = n;
    if (limit != Py_None) {
        if (!PyLong_CheckExact(limit)) {
            PyErr_SetString(PyExc_TypeError, "limit must be an exact int or None");
            return NULL;
        }
        Size k = PyNumber_AsSsize_t(limit, NULL);
        if (k < 0) {
            if (!PyErr_Occurred()) PyErr_SetString(PyExc_ValueError, "limit must be nonnegative");
            return NULL;
        }
        if (k < take) take = k;
    }
    if (!take) return PyTuple_New(0);
    if (n == 1) return Py_NewRef(rows);
    if (Py_EnterRecursiveCall(" in rank")) return NULL;
    /* Keep keyword arguments alive across calls into Python, even for a C
       caller that permits changes to its own keyword dictionary. */
    Py_INCREF(rows);
    Py_INCREF(primary);
    Py_INCREF(secondary);
    PyObject *result = kernel(rows, primary, secondary, take);
    Py_DECREF(secondary);
    Py_DECREF(primary);
    Py_DECREF(rows);
    Py_LeaveRecursiveCall();
    return result;
}

PyDoc_STRVAR(rank_doc,
"rank($module, /, rows, primary, secondary, limit=None)\n"
"--\n\n"
"Stable two-key sort of an exact tuple with an optional prefix.\n"
"Keys must be pure and homogeneous exact int, str or bytes per callback.");

static PyMethodDef methods[] = {
    {"rank", (PyCFunction)(void (*)(void))rank, METH_VARARGS | METH_KEYWORDS, rank_doc},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_rankbuckets", NULL, 0, methods, NULL, NULL, NULL, NULL
};

PyMODINIT_FUNC PyInit__rankbuckets(void) {
    return PyModule_Create(&module);
}
