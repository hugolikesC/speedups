/* Stable prefix sorting. Standard, GIL-enabled CPython 3.10 and newer. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stdint.h>
#include <string.h>

typedef union {
    uint64_t number;             /* sign bit flipped for unsigned comparisons */
    PyObject *object;            /* borrowed from the current key batch */
    Py_ssize_t end;              /* temporary run boundary in scratch only */
} Key;

typedef struct {
    Key key;
    PyObject *row;               /* borrowed from the input tuple */
} Item;

typedef struct {
    PyObject **refs;             /* independent of every permutation of Item */
    Py_ssize_t used;
} Batch;

static void
release_keys(Batch *batch)
{
    while (batch->used) {
        --batch->used;
        Py_DECREF(batch->refs[batch->used]);
    }
}

/* Each callback result has one owner until the next release_keys(). On the
   first oversized integer, change the whole batch to exact Python keys. */
static int
gather(Item *a, Py_ssize_t n, PyObject *fn, PyTypeObject **expected, Batch *batch)
{
    int numeric = (*expected == NULL || *expected == &PyLong_Type);
    for (Py_ssize_t i = 0; i < n; ++i) {
        if ((i & 16383) == 16383 && PyErr_CheckSignals() < 0)
            return -1;
        PyObject *v = PyObject_CallOneArg(fn, a[i].row);
        if (v == NULL)
            return -1;
        if (*expected == NULL) {
            if (!PyLong_CheckExact(v) && !PyUnicode_CheckExact(v) &&
                !PyBytes_CheckExact(v)) {
                Py_DECREF(v);
                PyErr_SetString(PyExc_TypeError, "expected an exact int, str or bytes key");
                return -1;
            }
            *expected = Py_TYPE(v);
            numeric = (*expected == &PyLong_Type);
        } else if (Py_TYPE(v) != *expected) {
            Py_DECREF(v);
            PyErr_SetString(PyExc_TypeError, "a key function returned mixed types");
            return -1;
        }
        batch->refs[batch->used++] = v;
        if (numeric) {
            int overflow;
            long long value = PyLong_AsLongLongAndOverflow(v, &overflow);
            if (value == -1 && PyErr_Occurred())
                return -1;
            if (!overflow) {
                a[i].key.number = (uint64_t)value ^ (UINT64_C(1) << 63);
                continue;
            }
            numeric = 0;
            for (Py_ssize_t j = 0; j < i; ++j)
                a[j].key.object = batch->refs[j];
        }
        a[i].key.object = v;
    }
    return numeric;
}

static inline int
less(Key a, Key b, int numeric)
{
    return numeric ? a.number < b.number
                   : PyObject_RichCompareBool(a.object, b.object, Py_LT);
}

static inline int
equal(Key a, Key b, int numeric)
{
    return numeric ? a.number == b.number
                   : PyObject_RichCompareBool(a.object, b.object, Py_EQ);
}

/* Keep minima in encounter order. A better minimum discards all older rows. */
static Py_ssize_t
minima(Item *a, Py_ssize_t n, int numeric)
{
    Py_ssize_t count = 1;
    for (Py_ssize_t i = 1; i < n; ++i) {
        int smaller = less(a[i].key, a[0].key, numeric);
        if (smaller < 0)
            return -1;
        if (smaller)
            count = 0;
        else {
            int match = equal(a[i].key, a[0].key, numeric);
            if (match < 0)
                return -1;
            if (!match)
                continue;
        }
        a[count++] = a[i];
    }
    return count;
}

/* Stable counting passes over the bytes that differ, low byte first. */
static int
radix(Item *a, Item *work, Py_ssize_t n)
{
    uint64_t differences = 0;
    int ordered = 1;
    for (Py_ssize_t i = 1; i < n; ++i) {
        differences |= a[i].key.number ^ a[0].key.number;
        ordered &= a[i - 1].key.number <= a[i].key.number;
    }
    if (ordered)
        return 0;
    Item *in = a, *out = work;
    for (unsigned shift = 0; differences; shift += 8, differences >>= 8) {
        if (!(differences & 255))
            continue;
        if (n >= 16384 && PyErr_CheckSignals() < 0)
            return -1;
        Py_ssize_t slots[256] = {0};
        for (Py_ssize_t i = 0; i < n; ++i)
            ++slots[(in[i].key.number >> shift) & 255];
        Py_ssize_t offset = 0;
        for (int d = 0; d < 256; ++d) {
            Py_ssize_t size = slots[d];
            slots[d] = offset;
            offset += size;
        }
        for (Py_ssize_t i = 0; i < n; ++i) {
            unsigned digit = (unsigned)(in[i].key.number >> shift) & 255;
            out[slots[digit]++] = in[i];
        }
        Item *swap = in;
        in = out;
        out = swap;
    }
    if (in != a)
        memcpy(a, in, (size_t)n * sizeof(*a));
    return 0;
}

/* Return a sorted prefix containing at least k entries and all ties at the
   cutoff (or all n if k >= n). A discarded entry already has k strictly
   smaller entries in its own half. It cannot affect any ancestor merge. */
static Py_ssize_t
merge_prefix(Item *a, Item *work, Py_ssize_t n, Py_ssize_t k, int numeric)
{
    if (n <= 16) {
        for (Py_ssize_t i = 1; i < n; ++i) {
            Item saved = a[i];
            Py_ssize_t j = i;
            while (j) {
                int lower = less(saved.key, a[j - 1].key, numeric);
                if (lower < 0)
                    return -1;
                if (!lower)
                    break;
                a[j] = a[j - 1];
                --j;
            }
            a[j] = saved;
        }
        return n;
    }
    Py_ssize_t mid = n / 2;
    Py_ssize_t left = merge_prefix(a, work, mid, k, numeric);
    if (left < 0)
        return -1;
    Py_ssize_t right = merge_prefix(a + mid, work + mid, n - mid, k, numeric);
    if (right < 0)
        return -1;
    if (n >= 16384 && PyErr_CheckSignals() < 0)
        return -1;
    if (n <= k) {
        int out_of_order = less(a[mid].key, a[mid - 1].key, numeric);
        if (out_of_order < 0)
            return -1;
        if (!out_of_order)
            return n;
    }

    Py_ssize_t i = 0, j = mid, used = 0, stop = mid + right;
    while (i < left || j < stop) {
        int from_right = i == left;
        if (!from_right && j < stop) {
            from_right = less(a[j].key, a[i].key, numeric);
            if (from_right < 0)
                return -1;
        }
        Item x = from_right ? a[j++] : a[i++];
        if (used >= k) {
            int tie = equal(x.key, work[k - 1].key, numeric);
            if (tie < 0)
                return -1;
            if (!tie)
                break;
        }
        work[used++] = x;
    }
    memcpy(a, work, (size_t)used * sizeof(*a));
    return used;
}

static Py_ssize_t
order(Item *a, Item *work, Py_ssize_t n, Py_ssize_t k, int numeric)
{
    if (k == 1)
        return minima(a, n, numeric);
    if (numeric && n >= 128)
        return radix(a, work, n) < 0 ? -1 : n;
    return merge_prefix(a, work, n, k, numeric);
}

static PyObject *
run(PyObject *rows, PyObject *primary, PyObject *secondary, Py_ssize_t k)
{
    Py_ssize_t n = PyTuple_GET_SIZE(rows);
    if (k > n)
        k = n;
    if (k == 0 || n <= 1)
        return PyTuple_GetSlice(rows, 0, k);

    const size_t width = sizeof(Item) * 2 + sizeof(PyObject *);
    if ((size_t)n > (size_t)PY_SSIZE_T_MAX / width)
        return PyErr_NoMemory();
    Item *a = PyMem_Malloc((size_t)n * width);
    if (a == NULL)
        return PyErr_NoMemory();
    Item *work = a + n;
    Batch batch = {(PyObject **)(work + n), 0};
    PyObject *result = NULL;
    PyTypeObject *expected = NULL;

    for (Py_ssize_t i = 0; i < n; ++i)
        a[i].row = PyTuple_GET_ITEM(rows, i);

    int numeric = gather(a, n, primary, &expected, &batch);
    if (numeric < 0)
        goto done;
    Py_ssize_t available = order(a, work, n, k, numeric);
    if (available < 0)
        goto done;

    /* Record each stop in the first scratch slot belonging to its run.
       A later sort can overwrite that run's scratch slots and no others. */
    int ties = 0;
    for (Py_ssize_t i = 0; i < k; ) {
        Py_ssize_t j = i + 1;
        while (j < available) {
            int same = equal(a[i].key, a[j].key, numeric);
            if (same < 0)
                goto done;
            if (!same)
                break;
            ++j;
        }
        ties |= j - i > 1;
        work[i].key.end = j;
        i = j;
    }
    release_keys(&batch);
    if (ties) {
        expected = NULL;
        for (Py_ssize_t i = 0; i < k; ) {
            Py_ssize_t j = work[i].key.end;
            if (j - i > 1) {
                numeric = gather(a + i, j - i, secondary, &expected, &batch);
                if (numeric < 0 || order(a + i, work + i, j - i, k - i, numeric) < 0)
                    goto done;
                release_keys(&batch);
            }
            i = j;
        }
    }
    result = PyTuple_New(k);
    if (result != NULL) {
        for (Py_ssize_t i = 0; i < k; ++i)
            PyTuple_SET_ITEM(result, i, Py_NewRef(a[i].row));
    }
done:
    release_keys(&batch);
    PyMem_Free(a);
    return result;
}

static PyObject *
rank(PyObject *module, PyObject *args, PyObject *kwargs)
{
    (void)module;
    PyObject *rows, *primary, *secondary, *limit = Py_None;
    static char *names[] = {"rows", "primary", "secondary", "limit", NULL};
    if (!PyArg_ParseTupleAndKeywords(args, kwargs, "OOO|O:rank", names,
                                     &rows, &primary, &secondary, &limit))
        return NULL;
    if (!PyTuple_CheckExact(rows)) {
        PyErr_SetString(PyExc_TypeError, "rows must be an exact tuple");
        return NULL;
    }
    if (!PyCallable_Check(primary) || !PyCallable_Check(secondary)) {
        PyErr_SetString(PyExc_TypeError, "both keys must be callable");
        return NULL;
    }
    Py_ssize_t k = PyTuple_GET_SIZE(rows);
    if (limit != Py_None) {
        if (!PyLong_CheckExact(limit)) {
            PyErr_SetString(PyExc_TypeError, "limit must be None or an exact int");
            return NULL;
        }
        k = PyNumber_AsSsize_t(limit, NULL);
        if (k < 0) {
            if (!PyErr_Occurred())
                PyErr_SetString(PyExc_ValueError, "limit must be nonnegative");
            return NULL;
        }
    }
    if (Py_EnterRecursiveCall(" in rank"))
        return NULL;
    /* A C caller may pass its own keyword dictionary to PyObject_Call.
       A callback can empty it while this invocation is still using the
       tuple and both callables. The limit has already been converted. */
    Py_INCREF(rows);
    Py_INCREF(primary);
    Py_INCREF(secondary);
    PyObject *result = run(rows, primary, secondary, k);
    Py_DECREF(secondary);
    Py_DECREF(primary);
    Py_DECREF(rows);
    Py_LeaveRecursiveCall();
    return result;
}

PyDoc_STRVAR(rank_doc,
    "rank(rows, primary, secondary, limit=None)\n"
    "Stable ascending tuple of original rows, truncated to limit.\n"
    "Use a plain tuple and pure, total callbacks with homogeneous exact int,\n"
    "str or bytes keys. Calls for unnecessary secondary keys are omitted.");

static PyMethodDef methods[] = {
    {"rank", (PyCFunction)(void (*)(void))rank, METH_VARARGS | METH_KEYWORDS, rank_doc},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_rankruns",
    .m_doc = "Stable ordering with selective tie breaking.",
    .m_size = 0,
    .m_methods = methods
};

PyMODINIT_FUNC
PyInit__rankruns(void)
{
    return PyModule_Create(&module);
}
