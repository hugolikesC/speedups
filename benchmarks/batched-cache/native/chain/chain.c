/* Per-stream scratch cache for GIL-enabled CPython 3.10+. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
# error "Use a GIL-enabled CPython 3.10+ build"
#endif

#define END_INDEX ((Py_ssize_t)-1)

typedef struct {
    PyObject *key, *value;    /* strong references, or both NULL */
    Py_hash_t hash;
    Py_ssize_t older, newer;  /* indices into this table only */
} Slot;

typedef struct {
    PyObject_HEAD
    PyObject *fn;
    Slot *slots;
    Py_ssize_t size, used, limit, newest;
    int busy;
} Cache;

/* A detached chain continues to own both references while destructors run. */
static void dispose(Slot *slots, Py_ssize_t index)
{
    while (index != END_INDEX) {
        Slot item = slots[index];
        index = item.older;
        Py_DECREF(item.key);
        Py_DECREF(item.value);
    }
    PyMem_Free(slots);
}

static void reset(Cache *c)
{
    Slot *slots = c->slots;
    Py_ssize_t newest = c->newest;
    c->slots = NULL;
    c->newest = END_INDEX;
    c->size = c->used = 0;
    dispose(slots, newest);
}

static int cache_traverse(PyObject *obj, visitproc visit, void *arg)
{
    Cache *c = (Cache *)obj;
    Py_VISIT(c->fn);
    for (Py_ssize_t i = c->newest; i != END_INDEX; i = c->slots[i].older) {
        Py_VISIT(c->slots[i].key);
        Py_VISIT(c->slots[i].value);
    }
    return 0;
}

static int cache_clear(PyObject *obj)
{
    Cache *c = (Cache *)obj;
    c->busy = 1;
    reset(c);
    Py_CLEAR(c->fn);
    return 0;
}

static void cache_dealloc(PyObject *obj)
{
    PyObject_GC_UnTrack(obj);
    Py_TRASHCAN_BEGIN(obj, cache_dealloc)
    cache_clear(obj);
    PyObject_GC_Del(obj);
    Py_TRASHCAN_END
}

static Py_ssize_t home(Py_hash_t hash, Py_ssize_t size)
{
    return (Py_ssize_t)((size_t)hash & (size_t)(size - 1));
}

static Py_ssize_t empty_index(Slot *slots, Py_ssize_t size, Py_hash_t hash)
{
    Py_ssize_t i = home(hash, size);
    while (slots[i].key != NULL)
        i = (i + 1) & (size - 1);
    return i;
}

/* No deletions during probing, at least half the table remains empty.
   Rebuilds select the most recently touched entries, newest first. */
static int rebuild(Cache *c, Py_ssize_t keep)
{
    Py_ssize_t size = 8;
    while (size / 2 <= keep) {
        if (size > PY_SSIZE_T_MAX / 2) {
            PyErr_NoMemory();
            return -1;
        }
        size *= 2;
    }
    if (size > PY_SSIZE_T_MAX / (Py_ssize_t)sizeof(Slot)) {
        PyErr_NoMemory();
        return -1;
    }
    Slot *fresh = PyMem_Calloc((size_t)size, sizeof(Slot));
    if (!fresh) {
        PyErr_NoMemory();
        return -1;
    }
    Slot *old = c->slots;
    Py_ssize_t src = c->newest, newest = END_INDEX, prior = END_INDEX;
    /* Transfer ownership. No Python calls until the new chain is installed. */
    for (Py_ssize_t n = 0; n < keep; n++) {
        Slot item = old[src];
        src = item.older;
        Py_ssize_t i = empty_index(fresh, size, item.hash);
        fresh[i] = item;
        fresh[i].older = END_INDEX;
        fresh[i].newer = prior;
        if (prior == END_INDEX)
            newest = i;
        else
            fresh[prior].older = i;
        prior = i;
    }
    c->size = size;
    c->used = keep;
    c->newest = newest;
    c->slots = fresh;
    /* Only the untransferred prefix still belongs to the old array. */
    dispose(old, src);
    return 0;
}

static void append_newest(Cache *c, Py_ssize_t i)
{
    Slot *s = c->slots;
    s[i].older = c->newest;
    s[i].newer = END_INDEX;
    if (c->newest != END_INDEX)
        s[c->newest].newer = i;
    c->newest = i;
}

static void touch(Cache *c, Py_ssize_t i)
{
    if (i == c->newest)
        return;
    Slot *s = c->slots;
    Py_ssize_t older = s[i].older, newer = s[i].newer;
    s[newer].older = older;
    if (older != END_INDEX)
        s[older].newer = newer;
    append_newest(c, i);
}

/* key is pinned by the caller's private tuple. Return a new reference. */
static PyObject *lookup(Cache *c, PyObject *key)
{
    Py_hash_t hash = PyObject_Hash(key);
    if (hash == -1)
        return NULL;
    if (!c->slots && rebuild(c, 0) < 0)
        return NULL;
    Py_ssize_t i = home(hash, c->size);
    while (c->slots[i].key) {
        Slot *s = &c->slots[i];
        if (s->hash == hash) {
            /* Both strings are exact. No user equality dispatch. */
            int same = s->key == key ? 1 : PyObject_RichCompareBool(s->key, key, Py_EQ);
            if (same < 0)
                return NULL;
            if (same) {
                touch(c, i);
                return Py_NewRef(s->value);
            }
        }
        i = (i + 1) & (c->size - 1);
    }
    if (c->used >= c->size / 2) {
        if (rebuild(c, c->used) < 0)
            return NULL;
        i = empty_index(c->slots, c->size, hash);
    }
    /* The stream owns fn, and the busy guard prevents any nested mutation. */
    PyObject *answer = PyObject_CallOneArg(c->fn, key);
    if (!answer)
        return NULL;
    Slot *s = &c->slots[i];
    s->key = Py_NewRef(key);
    s->value = Py_NewRef(answer);
    s->hash = hash;
    append_newest(c, i);
    c->used++;
    return answer;
}

static PyObject *cache_call(PyObject *obj, PyObject *args, PyObject *kwargs)
{
    Cache *c = (Cache *)obj;
    if (c->busy || !c->fn) {
        PyErr_SetString(PyExc_RuntimeError, "cache busy or cleared");
        return NULL;
    }
    if (kwargs && PyDict_Size(kwargs)) {
        PyErr_SetString(PyExc_TypeError, "only one positional list is accepted");
        return NULL;
    }
    PyObject *batch;
    if (!PyArg_UnpackTuple(args, "serve", 1, 1, &batch))
        return NULL;
    if (!PyList_CheckExact(batch)) {
        PyErr_SetString(PyExc_TypeError, "each batch must be a plain list");
        return NULL;
    }
    /* args pins batch. The new tuple owns every ID even if the evaluator
       mutates or drops its list. No mutable-list storage crosses re-entry. */
    Py_INCREF(obj);
    c->busy = 1;
    PyObject *keys = PyList_AsTuple(batch);
    PyObject *out = keys ? PyList_New(0) : NULL;
    if (!out)
        goto fail;
    for (Py_ssize_t i = 0; i < PyTuple_GET_SIZE(keys); i++) {
        PyObject *key = PyTuple_GET_ITEM(keys, i);
        if (!PyUnicode_CheckExact(key)) {
            PyErr_SetString(PyExc_TypeError, "each request must be a plain string");
            goto fail;
        }
        PyObject *value = lookup(c, key);
        if (!value)
            goto fail;
        int result = PyList_Append(out, value);
        Py_DECREF(value);
        if (result < 0)
            goto fail;
    }
    if (c->used > c->limit && rebuild(c, c->limit) < 0)
        goto fail;
    Py_DECREF(keys);
    c->busy = 0;
    Py_DECREF(obj);
    return out;

fail:
    /* Keep the original exception intact across arbitrary finalizers. */
    {
#if PY_VERSION_HEX >= 0x030C0000
        PyObject *error = PyErr_GetRaisedException();
#else
        PyObject *type, *value, *tb;
        PyErr_Fetch(&type, &value, &tb);
#endif
        reset(c);
        Py_XDECREF(out);
        Py_XDECREF(keys);
        c->busy = 0;
        Py_DECREF(obj);
#if PY_VERSION_HEX >= 0x030C0000
        PyErr_SetRaisedException(error);
#else
        PyErr_Restore(type, value, tb);
#endif
        return NULL;
    }
}

static PyTypeObject cache_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_chain._Cache",
    .tp_basicsize = sizeof(Cache),
    .tp_dealloc = cache_dealloc,
    .tp_call = cache_call,
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_traverse = cache_traverse,
    .tp_clear = cache_clear,
};

static PyObject *make_cache(PyObject *module, PyObject *args)
{
    (void)module;
    PyObject *fn, *limit;
    if (!PyArg_UnpackTuple(args, "_make", 2, 2, &fn, &limit))
        return NULL;
    if (!PyLong_CheckExact(limit) || !PyCallable_Check(fn)) {
        PyErr_SetString(PyExc_TypeError, "expected callable and plain integer");
        return NULL;
    }
    Py_ssize_t k = PyLong_AsSsize_t(limit);
    if (k == -1 && PyErr_Occurred())
        return NULL;
    if (k < 1) {
        PyErr_SetString(PyExc_ValueError, "max_entries must be positive");
        return NULL;
    }
    Cache *c = PyObject_GC_New(Cache, &cache_type);
    if (!c)
        return NULL;
    c->fn = Py_NewRef(fn);
    c->slots = NULL;
    c->size = c->used = 0;
    c->limit = k;
    c->newest = END_INDEX;
    c->busy = 0;
    PyObject_GC_Track(c);
    return (PyObject *)c;
}

static PyMethodDef methods[] = {
    {"_make", make_cache, METH_VARARGS, "Build a per-stream callable."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef definition = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_chain",
    .m_size = -1,
    .m_methods = methods,
};

PyMODINIT_FUNC PyInit__chain(void)
{
    if (PyType_Ready(&cache_type) < 0)
        return NULL;
    return PyModule_Create(&definition);
}
