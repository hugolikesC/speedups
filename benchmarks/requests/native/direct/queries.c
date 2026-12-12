/* Checked direct memoization for scalar NestedQueries, GIL-enabled CPython. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stddef.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastqueries requires GIL-enabled CPython 3.10 or newer"
#endif

enum { MAX_DEPTH = 24 };

typedef struct Engine Engine;
typedef struct {
    PyObject_HEAD
    vectorcallfunc call;
    Engine *owner;           /* Borrowed. Detached before the owner's release. */
} Endpoint;

struct Engine {
    PyObject_HEAD
    PyObject *compute, *weakrefs;
    PyThreadState *thread;       /* Borrowed while apply is running. */
    Endpoint *reader, *asker;
    PyObject **inputs, **memo;  /* Each non-NULL pointer owns one reference. */
    Py_ssize_t size, count;
    Py_ssize_t *live, used;     /* Populated memo indices, with no duplicates. */
    unsigned char *heights;
    Py_ssize_t current;
    int depth, busy, failed;
};

static inline int scalar(PyObject *x)
{
    if (PyLong_CheckExact(x)) {
        int overflow = 0;
        long long n = PyLong_AsLongLongAndOverflow(x, &overflow);
        if (n == -1 && PyErr_Occurred())
            return -1;
        if (overflow || n < -1000000000000000000LL || n > 1000000000000000000LL) {
            PyErr_SetString(PyExc_ValueError, "integer outside [-10**18, 10**18]");
            return -1;
        }
    }
    else if (x != Py_None && !PyUnicode_CheckExact(x) && !PyBytes_CheckExact(x)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain int, str, bytes or None");
        return -1;
    }
    return 0;
}

static inline Py_ssize_t index_of(PyObject *obj, Py_ssize_t stop)
{
    if (!PyLong_CheckExact(obj)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain integer index");
        return -1;
    }
    Py_ssize_t i = PyLong_AsSsize_t(obj);
    if (i < 0 || i >= stop) {
        /* This includes an integer too large for Py_ssize_t. */
        PyErr_SetString(PyExc_IndexError, "index out of range");
        return -1;
    }
    return i;
}

static void forget(Engine *e)
{
    while (e->used) {
        Py_ssize_t i = e->live[--e->used];
        Py_CLEAR(e->memo[i]);
    }
}

/* Return a borrowed pointer to a newly populated memo slot. The application
   keeps the engine alive and forbids reentry until all answers are copied. */
static PyObject *miss(Engine *e, Py_ssize_t q, PyObject *key)
{
    if (Py_EnterRecursiveCall(" while computing a nested answer"))
        return NULL;
    Py_ssize_t parent = e->current;
    e->current = q;
    e->depth++;
    e->heights[q] = 1;
    PyObject *args[] = {NULL, key, (PyObject *)e->reader, (PyObject *)e->asker};
    PyObject *value = PyObject_Vectorcall(e->compute, args + 1,
                                         PY_VECTORCALL_ARGUMENTS_OFFSET | 3, NULL);
    e->depth--;
    e->current = parent;
    Py_LeaveRecursiveCall();
    if (!value)
        return NULL;
    if (e->failed) {
        Py_DECREF(value);
        PyErr_SetString(PyExc_RuntimeError, "compute suppressed an error from read or ask");
        return NULL;
    }
    if (scalar(value) < 0) {
        Py_DECREF(value);
        return NULL;
    }
    /* A child is strictly smaller, so it cannot populate this slot. */
    e->memo[q] = value;
    e->live[e->used++] = q;
    return value;
}

static inline int one_arg(size_t nargsf, PyObject *names, const char *expected)
{
    Py_ssize_t n = PyVectorcall_NARGS(nargsf);
    Py_ssize_t k = names ? PyTuple_GET_SIZE(names) : 0;
    if ((!k && n == 1) || (k == 1 && !n &&
            PyUnicode_CompareWithASCIIString(PyTuple_GET_ITEM(names, 0), expected) == 0))
        return 1;
    PyErr_SetString(PyExc_TypeError, "expected one index");
    return 0;
}

static PyObject *read_slot(PyObject *self, PyObject *const *args,
                           size_t nargsf, PyObject *names)
{
    Engine *e = ((Endpoint *)self)->owner;
    if (!e || !e->depth || e->thread != PyThreadState_Get()) {
        PyErr_SetString(PyExc_RuntimeError, "read outside a computation");
        return NULL;
    }
    if (!one_arg(nargsf, names, "i"))
        return NULL;
    Py_ssize_t i = index_of(args[0], e->size);
    if (i < 0) {
        e->failed = 1;
        return NULL;
    }
    return Py_NewRef(e->inputs[i]);
}

static PyObject *ask_child(PyObject *self, PyObject *const *args,
                           size_t nargsf, PyObject *names)
{
    Engine *e = ((Endpoint *)self)->owner;
    if (!e || !e->depth || e->thread != PyThreadState_Get()) {
        PyErr_SetString(PyExc_RuntimeError, "ask outside a computation");
        return NULL;
    }
    if (!one_arg(nargsf, names, "q"))
        return NULL;
    Py_ssize_t q = index_of(args[0], e->count);
    if (q < 0)
        goto fail;
    if (q >= e->current) {
        PyErr_SetString(PyExc_ValueError, "a child question must have a smaller index");
        goto fail;
    }
    if (e->depth >= MAX_DEPTH)
        goto too_deep;
    PyObject *v = e->memo[q];
    if (!v) {
        v = miss(e, q, args[0]);
        if (!v)
            goto fail;
    }
    /* A hit contributes the entire previously computed subtree. */
    int h = e->heights[q];
    if (e->depth + h > MAX_DEPTH)
        goto too_deep;
    if (e->heights[e->current] <= h)
        e->heights[e->current] = (unsigned char)(h + 1);
    return Py_NewRef(v);
too_deep:
    PyErr_SetString(PyExc_ValueError, "query depth exceeds 24");
fail:
    e->failed = 1;
    return NULL;
}

static PyTypeObject endpoint_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_fastqueries._Callback",
    .tp_basicsize = sizeof(Endpoint),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_VECTORCALL |
                Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_vectorcall_offset = offsetof(Endpoint, call),
    .tp_call = PyVectorcall_Call,
};

static Endpoint *endpoint(Engine *e, vectorcallfunc call)
{
    Endpoint *obj = PyObject_New(Endpoint, &endpoint_type);
    if (obj) {
        obj->call = call;
        obj->owner = e;
    }
    return obj;
}

typedef struct {
    Py_ssize_t index;
    PyObject *value;          /* Borrowed from the exact dict until commit. */
} Edit;

/* Validate both inputs before changing anything. Exact scalar comparisons
   cannot run user-defined methods. No callback sees an uncommitted batch. */
static PyObject *batch(Engine *e, PyObject *edits, PyObject *requests)
{
    if (!PyDict_CheckExact(edits) || !PyTuple_CheckExact(requests)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain dict and a plain tuple");
        return NULL;
    }
    Py_ssize_t n = PyTuple_GET_SIZE(requests), m = PyDict_Size(edits);
    Edit local_edits[32], *pending = local_edits;
    Py_ssize_t local_roots[128], *roots = local_roots;
    PyObject *out = NULL;
    if (m > 32) {
        if ((size_t)m > (size_t)PY_SSIZE_T_MAX / sizeof(Edit))
            return PyErr_NoMemory();
        pending = PyMem_New(Edit, m);
        if (!pending)
            return PyErr_NoMemory();
    }
    Py_ssize_t pos = 0, changed = 0;
    PyObject *k, *v;
    while (PyDict_Next(edits, &pos, &k, &v)) {
        Py_ssize_t i = index_of(k, e->size);
        if (i < 0 || scalar(v) < 0)
            goto done;
        PyObject *old = e->inputs[i];
        if (old == v)
            continue;
        if (!changed && e->used && Py_TYPE(old) == Py_TYPE(v)) {
            int equal = PyObject_RichCompareBool(old, v, Py_EQ);
            if (equal < 0)
                goto done;
            if (equal)
                continue;
        }
        pending[changed++] = (Edit){i, v};
    }
    if (n > 128) {
        roots = PyMem_New(Py_ssize_t, n);
        if (!roots) {
            PyErr_NoMemory();
            goto done;
        }
    }
    for (Py_ssize_t j = 0; j < n; j++) {
        roots[j] = index_of(PyTuple_GET_ITEM(requests, j), e->count);
        if (roots[j] < 0)
            goto done;
    }

    if (changed) {
        forget(e);
        for (Py_ssize_t j = 0; j < changed; j++) {
            Edit edit = pending[j];
            Py_SETREF(e->inputs[edit.index], Py_NewRef(edit.value));
        }
    }
    e->failed = 0;
    for (Py_ssize_t j = 0; j < n; j++) {
        Py_ssize_t q = roots[j];
        if (!e->memo[q] && !miss(e, q, PyTuple_GET_ITEM(requests, j))) {
            forget(e);
            goto done;
        }
    }
    /* Finish all Python calls before making the immutable output tuple. */
    out = PyTuple_New(n);
    if (!out) {
        forget(e);
        goto done;
    }
    for (Py_ssize_t j = 0; j < n; j++)
        PyTuple_SET_ITEM(out, j, Py_NewRef(e->memo[roots[j]]));
done:
    if (pending != local_edits)
        PyMem_Free(pending);
    if (roots != local_roots)
        PyMem_Free(roots);
    return out;
}

static PyObject *apply(PyObject *self, PyObject *args, PyObject *kwargs)
{
    static char *keys[] = {"edits", "requests", NULL};
    Engine *e = (Engine *)self;
    if (e->busy) {
        PyErr_SetString(PyExc_RuntimeError, "query engine already in use");
        return NULL;
    }
    e->busy = 1;
    e->thread = PyThreadState_Get();
    PyObject *edits, *requests, *out = NULL;
    if (PyArg_ParseTupleAndKeywords(args, kwargs, "OO:apply", keys, &edits, &requests))
        out = batch(e, edits, requests);
    e->thread = NULL;
    e->busy = 0;
    return out;
}

static PyObject *clear_answers(PyObject *self, PyObject *unused)
{
    (void)unused;
    Engine *e = (Engine *)self;
    if (e->busy) {
        PyErr_SetString(PyExc_RuntimeError, "query engine already in use");
        return NULL;
    }
    forget(e);
    Py_RETURN_NONE;
}

static int visit_engine(PyObject *self, visitproc visit, void *arg)
{
    Engine *e = (Engine *)self;
    Py_VISIT(e->compute);
    Py_VISIT(e->reader);
    Py_VISIT(e->asker);
    for (Py_ssize_t i = 0; i < e->size; i++)
        Py_VISIT(e->inputs[i]);
    for (Py_ssize_t j = 0; j < e->used; j++)
        Py_VISIT(e->memo[e->live[j]]);
    return 0;
}

static int release(PyObject *self)
{
    Engine *e = (Engine *)self;
    e->busy = 1;
    if (e->reader)
        e->reader->owner = NULL;
    if (e->asker)
        e->asker->owner = NULL;
    Py_CLEAR(e->reader);
    Py_CLEAR(e->asker);
    forget(e);
    while (e->size) {
        Py_ssize_t i = --e->size;
        Py_CLEAR(e->inputs[i]);
    }
    Py_CLEAR(e->compute);
    return 0;
}

static void destroy(PyObject *self)
{
    Engine *e = (Engine *)self;
    PyObject_GC_UnTrack(self);
    if (e->weakrefs)
        PyObject_ClearWeakRefs(self);
    release(self);
    PyMem_Free(e->inputs);
    PyMem_Free(e->memo);
    PyMem_Free(e->live);
    PyMem_Free(e->heights);
    PyObject_GC_Del(self);
}

#define KEYWORDS(fn) (PyCFunction)(void (*)(void))(fn), METH_VARARGS | METH_KEYWORDS
static PyMethodDef methods[] = {
    {"apply", KEYWORDS(apply), "Commit validated edits and return ordered answers."},
    {"clear", clear_answers, METH_NOARGS, "Drop all answers, retaining current inputs."},
    {NULL, NULL, 0, NULL}
};

static PyTypeObject engine_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_fastqueries.Engine",
    .tp_basicsize = sizeof(Engine),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_weaklistoffset = offsetof(Engine, weakrefs),
    .tp_methods = methods,
    .tp_dealloc = destroy,
    .tp_clear = release,
    .tp_traverse = visit_engine,
};

static PyObject *make(PyObject *module, PyObject *args, PyObject *kwargs)
{
    (void)module;
    static char *keys[] = {"initial", "count", "compute", NULL};
    PyObject *initial, *count, *compute;
    if (!PyArg_ParseTupleAndKeywords(args, kwargs, "OOO:make", keys,
                                     &initial, &count, &compute))
        return NULL;
    if (!PyTuple_CheckExact(initial) || !PyLong_CheckExact(count)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain tuple and plain integer count");
        return NULL;
    }
    int overflow = 0;
    long long n = PyLong_AsLongLongAndOverflow(count, &overflow);
    if (n == -1 && PyErr_Occurred())
        return NULL;
    if (overflow < 0 || (!overflow && n < 0)) {
        PyErr_SetString(PyExc_ValueError, "question count must be nonnegative");
        return NULL;
    }
    if (!PyCallable_Check(compute)) {
        PyErr_SetString(PyExc_TypeError, "expected a callable compute");
        return NULL;
    }
    Py_ssize_t size = PyTuple_GET_SIZE(initial);
    for (Py_ssize_t i = 0; i < size; i++)
        if (scalar(PyTuple_GET_ITEM(initial, i)) < 0)
            return NULL;
    if (overflow > 0 || n > PY_SSIZE_T_MAX) {
        PyErr_SetString(PyExc_OverflowError, "question count too large");
        return NULL;
    }
    if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(PyObject *) ||
        (size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(Py_ssize_t))
        return PyErr_NoMemory();

    Engine *e = PyObject_GC_New(Engine, &engine_type);
    if (!e)
        return NULL;
    e->compute = Py_NewRef(compute);
    e->weakrefs = NULL;
    e->thread = NULL;
    e->reader = e->asker = NULL;
    e->count = (Py_ssize_t)n;
    e->size = e->used = e->current = 0;
    e->busy = e->depth = e->failed = 0;
    e->inputs = size ? PyMem_New(PyObject *, size) : NULL;
    e->memo = n ? PyMem_Calloc(e->count, sizeof(PyObject *)) : NULL;
    e->live = n ? PyMem_New(Py_ssize_t, e->count) : NULL;
    e->heights = n ? PyMem_New(unsigned char, e->count) : NULL;
    if ((size && !e->inputs) || (n && (!e->memo || !e->live || !e->heights))) {
        PyErr_NoMemory();
        goto fail;
    }
    e->reader = endpoint(e, read_slot);
    if (!e->reader)
        goto fail;
    e->asker = endpoint(e, ask_child);
    if (!e->asker)
        goto fail;
    for (Py_ssize_t i = 0; i < size; i++)
        e->inputs[i] = Py_NewRef(PyTuple_GET_ITEM(initial, i));
    e->size = size;
    PyObject_GC_Track(e);
    return (PyObject *)e;
fail:
    Py_DECREF(e);
    return NULL;
}

static PyMethodDef functions[] = {
    {"make", KEYWORDS(make), "Construct a checked direct query engine."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fastqueries",
    .m_doc = "Checked scalar query memo shared only between identical input states.",
    .m_size = 0,
    .m_methods = functions,
};

PyMODINIT_FUNC PyInit__fastqueries(void)
{
    if (PyType_Ready(&endpoint_type) < 0 || PyType_Ready(&engine_type) < 0)
        return NULL;
    return PyModule_Create(&module);
}
