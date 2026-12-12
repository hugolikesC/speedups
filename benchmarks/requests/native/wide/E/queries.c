/* Nested queries using exact reverse dependencies. Based on the checked
   benchmarks/requests/native/masked/queries.c API for GIL CPython 3.10+. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastqueries requires regular GIL-enabled CPython 3.10+"
#endif

enum { MAX_DEPTH = 24, INLINE_EDGES = 2, SHORT_BATCH = 32 };
_Static_assert(MAX_DEPTH <= 32, "each active depth needs one pending bit");

typedef struct Entry Entry;
typedef struct Engine Engine;
typedef struct Edge Edge;

/* One source per input and per question. The bits belong to the active
   recursion depths and suppress duplicate reads, including nested ones. */
typedef struct {
    Edge *users;
    uint32_t pending;
} Source;

/* Edges are staged as source pointers while a question runs. Once the
   array has its final address, link each edge into its source's user list.
   A backlink makes removal independent of the number of other users. */
struct Edge {
    Entry *user;
    Edge **back;
    union {
        Source *target;
        Edge *next;
    };
};

struct Entry {
    PyObject *answer;           /* NULL is the complete cache-miss test. */
    Entry *next;                /* Linked once, including unfinished misses. */
    Source result;
    Edge *edges;
    size_t used;
    unsigned height;
    Edge local[INLINE_EDGES];
};

typedef struct {
    PyObject_HEAD
    vectorcallfunc call;
    Engine *owner;      /* Borrowed only while apply is on the C stack. */
} Callback;

typedef struct {
    Py_ssize_t id;
    Entry *cell;
    unsigned depth;
    uint32_t bit;
    size_t capacity;
} Frame;

struct Engine {
    PyObject_HEAD
    PyObject *compute;
    PyObject *weakrefs;
    PyObject **values;
    Py_ssize_t size, count;
    Entry *table;
    Source *inputs;
    Entry *live;
    Callback *reader, *asker;
    Frame *frame;
    PyThreadState *thread;
    int busy, failed;
};

static PyTypeObject engine_type;
static PyTypeObject callback_type;

/* No user comparison, coercion or truth test at the validation boundary. */
static inline int scalar(PyObject *v)
{
    if (PyLong_CheckExact(v)) {
        int overflow = 0;
        long long n = PyLong_AsLongLongAndOverflow(v, &overflow);
        if (n == -1 && PyErr_Occurred())
            return -1;
        if (overflow || n < -1000000000000000000LL || n > 1000000000000000000LL) {
            PyErr_SetString(PyExc_ValueError, "integer outside [-10**18, 10**18]");
            return -1;
        }
        return 0;
    }
    if (v == Py_None || PyUnicode_CheckExact(v) || PyBytes_CheckExact(v))
        return 0;
    PyErr_SetString(PyExc_TypeError, "expected a plain int, str, bytes or None");
    return -1;
}

static inline Py_ssize_t index_of(PyObject *obj, Py_ssize_t stop)
{
    if (!PyLong_CheckExact(obj)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain integer index");
        return -1;
    }
    Py_ssize_t i = PyLong_AsSsize_t(obj);
    if (i < 0 || i >= stop) {
        /* Even integers too large for a C index are out-of-range indices. */
        PyErr_SetString(PyExc_IndexError, "index out of range");
        return -1;
    }
    return i;
}

/* Positional arguments use the vector directly. Match the public keyword
   names too, without turning every hot call into an argument tuple. */
static int unpack(PyObject *const *args, Py_ssize_t n, PyObject *names,
                  const char *const *params, Py_ssize_t count, PyObject **out)
{
    Py_ssize_t k = names ? PyTuple_GET_SIZE(names) : 0;
    if (n > count || k != count - n)
        goto error;
    for (Py_ssize_t i = 0; i < count; ++i)
        out[i] = i < n ? args[i] : NULL;
    for (Py_ssize_t j = 0; j < k; ++j) {
        PyObject *key = PyTuple_GET_ITEM(names, j);
        Py_ssize_t i = n;
        while (i < count && PyUnicode_CompareWithASCIIString(key, params[i]) != 0)
            ++i;
        if (i == count || out[i])
            goto error;
        out[i] = args[n + j];
    }
    return 0;
error:
    PyErr_SetString(PyExc_TypeError, "wrong number or names of arguments");
    return -1;
}

static void free_edges(Entry *cell)
{
    if (cell->edges != cell->local)
        PyMem_Free(cell->edges);
    cell->edges = cell->local;
    cell->used = 0;
}

static void drop_cache(Engine *e)
{
    /* All lists go away together. Never traverse a partially linked graph. */
    for (Entry *cell = e->live; cell; cell = cell->next) {
        free_edges(cell);
        Py_XDECREF(cell->answer);
    }
    e->live = NULL;
    PyMem_Free(e->table);
    PyMem_Free(e->inputs);
    e->table = NULL;
    e->inputs = NULL;
}

static int open_cache(Engine *e)
{
    /* Called only after a nonempty request has passed validation. */
    e->table = PyMem_Calloc((size_t)e->count, sizeof(Entry));
    if (!e->table) {
        PyErr_NoMemory();
        return -1;
    }
    return 0;
}

static int grow_edges(Frame *frame)
{
    Entry *cell = frame->cell;
    size_t cap = frame->capacity;
    if (cap > (size_t)PY_SSIZE_T_MAX / (2 * sizeof(Edge))) {
        PyErr_NoMemory();
        return -1;
    }
    int local = cell->edges == cell->local;
    Edge *old = local ? NULL : cell->edges;
    Edge *edges = PyMem_Realloc(old, 2 * cap * sizeof(Edge));
    if (!edges) {
        PyErr_NoMemory();
        return -1;
    }
    if (local)
        memcpy(edges, cell->local, sizeof(cell->local));
    cell->edges = edges;
    frame->capacity = 2 * cap;
    return 0;
}

static inline int depend(Frame *frame, Source *source)
{
    if (source->pending & frame->bit)
        return 0;
    Entry *cell = frame->cell;
    if (cell->used == frame->capacity && grow_edges(frame) < 0)
        return -1;
    source->pending |= frame->bit;
    cell->edges[cell->used++].target = source;
    return 0;
}

static void link_edges(Frame *frame)
{
    Entry *cell = frame->cell;
    for (size_t j = 0; j < cell->used; ++j) {
        Edge *edge = &cell->edges[j];
        Source *s = edge->target;
        s->pending &= ~frame->bit;
        edge->user = cell;
        edge->next = s->users;
        edge->back = &s->users;
        if (edge->next)
            edge->next->back = &edge->next;
        s->users = edge;
    }
}

/* Remove all incoming dependencies before following this answer's users.
   A diamond reaches each invalidated entry once. Along a reverse path the
   saved logical heights strictly increase, so recursion is bounded by 24. */
static void invalidate(Source *source)
{
    while (source->users) {
        Entry *cell = source->users->user;
        for (size_t j = 0; j < cell->used; ++j) {
            Edge *edge = &cell->edges[j];
            *edge->back = edge->next;
            if (edge->next)
                edge->next->back = edge->back;
        }
        free_edges(cell);
        Py_CLEAR(cell->answer);
        if (cell->result.users)
            invalidate(&cell->result);
    }
}

static int compute_miss(Engine *e, Entry *cell, Py_ssize_t id, PyObject *q);

static inline Engine *active(PyObject *self)
{
    Engine *e = ((Callback *)self)->owner;
    if (!e || !e->frame || e->thread != PyThreadState_Get()) {
        PyErr_SetString(PyExc_RuntimeError, "callback outside a computation");
        return NULL;
    }
    if (e->failed) {
        PyErr_SetString(PyExc_RuntimeError, "compute suppressed an error from read or ask");
        return NULL;
    }
    return e;
}

static inline PyObject *argument(PyObject *const *args, size_t nargsf,
                                 PyObject *names, const char *name)
{
    Py_ssize_t n = PyVectorcall_NARGS(nargsf);
    if (n == 1 && (!names || !PyTuple_GET_SIZE(names)))
        return args[0];
    if (!n && names && PyTuple_GET_SIZE(names) == 1 &&
        PyUnicode_CompareWithASCIIString(PyTuple_GET_ITEM(names, 0), name) == 0)
        return args[0];
    PyErr_SetString(PyExc_TypeError, "expected a single index");
    return NULL;
}

static PyObject *read_input(PyObject *self, PyObject *const *args,
                            size_t nargsf, PyObject *names)
{
    Engine *e = active(self);
    if (!e)
        return NULL;
    PyObject *key = argument(args, nargsf, names, "i");
    Py_ssize_t i = key ? index_of(key, e->size) : -1;
    if (i < 0)
        goto failed;
    /* Purely constant paths need no array of per-input subscribers. */
    if (!e->inputs) {
        e->inputs = PyMem_Calloc((size_t)e->size, sizeof(Source));
        if (!e->inputs) {
            PyErr_NoMemory();
            goto failed;
        }
    }
    if (depend(e->frame, &e->inputs[i]) < 0)
        goto failed;
    return Py_NewRef(e->values[i]);
failed:
    e->failed = 1;
    return NULL;
}

static PyObject *ask_child(PyObject *self, PyObject *const *args,
                           size_t nargsf, PyObject *names)
{
    Engine *e = active(self);
    if (!e)
        return NULL;
    Frame *parent = e->frame;
    PyObject *q = argument(args, nargsf, names, "q");
    Py_ssize_t id = q ? index_of(q, e->count) : -1;
    if (id < 0)
        goto failed;
    if (id >= parent->id) {
        PyErr_SetString(PyExc_ValueError, "a child question must have a smaller index");
        goto failed;
    }
    if (parent->depth >= MAX_DEPTH)
        goto too_deep;
    Entry *child = &e->table[id];
    if (!child->answer && compute_miss(e, child, id, q) < 0)
        goto failed;
    if (parent->depth + child->height > MAX_DEPTH)
        goto too_deep;

    /* A node with no dynamic dependencies is constant. Even a constant
       child contributes to the height used to check cached subtrees. */
    Entry *outer = parent->cell;
    if (child->height >= outer->height)
        outer->height = child->height + 1;
    if (child->used && depend(parent, &child->result) < 0)
        goto failed;
    return Py_NewRef(child->answer);

too_deep:
    PyErr_SetString(PyExc_ValueError, "query depth exceeds 24");
failed:
    e->failed = 1;
    return NULL;
}

static Callback *callback(vectorcallfunc fn)
{
    Callback *cb = PyObject_New(Callback, &callback_type);
    if (cb) {
        cb->call = fn;
        cb->owner = NULL;
    }
    return cb;
}

/* The engine owns these small callable objects. Their temporary reverse
   link is borrowed, guarded by the current thread and revoked on every exit.
   Never lend an escaped callback to a subsequent batch. */
static int connect(Engine *e)
{
    if (!e->reader && !(e->reader = callback(read_input)))
        return -1;
    if (!e->asker && !(e->asker = callback(ask_child)))
        return -1;
    e->thread = PyThreadState_Get();
    e->reader->owner = e;
    e->asker->owner = e;
    return 0;
}

static void disconnect(Engine *e)
{
    e->thread = NULL;
    if (e->reader) {
        e->reader->owner = NULL;
        if (Py_REFCNT(e->reader) != 1)
            Py_CLEAR(e->reader);
    }
    if (e->asker) {
        e->asker->owner = NULL;
        if (Py_REFCNT(e->asker) != 1)
            Py_CLEAR(e->asker);
    }
}

static int compute_miss(Engine *e, Entry *cell, Py_ssize_t id, PyObject *q)
{
    if (!e->thread && connect(e) < 0)
        return -1;
    if (Py_EnterRecursiveCall(" while evaluating a nested query"))
        return -1;

    Frame *prior = e->frame;
    unsigned depth = prior ? prior->depth + 1 : 1;
    Frame frame = {id, cell, depth, UINT32_C(1) << (depth - 1), INLINE_EDGES};
    /* Track a first visit before any callback can allocate overflow edges.
       Invalidation leaves height nonzero, keeping this list duplicate-free. */
    if (!cell->height) {
        cell->next = e->live;
        e->live = cell;
        cell->edges = cell->local;
    }
    cell->height = 1;
    PyObject *args[] = {NULL, q, (PyObject *)e->reader, (PyObject *)e->asker};
    e->frame = &frame;
    PyObject *answer = PyObject_Vectorcall(e->compute, args + 1,
                                          3 | PY_VECTORCALL_ARGUMENTS_OFFSET, NULL);
    e->frame = prior;
    Py_LeaveRecursiveCall();
    if (!answer)
        return -1;
    if (e->failed || scalar(answer) < 0) {
        if (e->failed)
            PyErr_SetString(PyExc_RuntimeError, "compute suppressed an error from read or ask");
        e->failed = 1;
        Py_DECREF(answer);
        return -1;
    }
    link_edges(&frame);
    cell->answer = answer;
    return 0;
}

/* Convert validated IDs into borrowed answers in place. No edits can
   invalidate them before the result tuple is filled. */
typedef union {
    Py_ssize_t id;
    PyObject *answer;
} Request;

/* On a read-only batch, save a prefix of hits during validation itself.
   No callback can run until every argument has passed the checks. */
static Py_ssize_t validate(Engine *e, PyObject *edits, PyObject *requests, Request *items)
{
    Py_ssize_t n = PyTuple_GET_SIZE(requests), ready = 0, j = 0;
    if (PyDict_Size(edits)) {
        Py_ssize_t pos = 0;
        PyObject *key, *v;
        while (PyDict_Next(edits, &pos, &key, &v)) {
            if (index_of(key, e->size) < 0 || scalar(v) < 0)
                return -1;
        }
    } else if (e->table) {
        while (j < n) {
            Py_ssize_t id = index_of(PyTuple_GET_ITEM(requests, j), e->count);
            if (id < 0)
                return -1;
            PyObject *answer = e->table[id].answer;
            if (!answer) {
                items[j++].id = id;
                break;
            }
            items[j++].answer = answer;
            ++ready;
        }
    }
    for (; j < n; ++j) {
        items[j].id = index_of(PyTuple_GET_ITEM(requests, j), e->count);
        if (items[j].id < 0)
            return -1;
    }
    return ready;
}

/* Only exact immutable scalars pass validation. There is no callback
   between validation and the end of the dict traversal. */
static int commit(Engine *e, PyObject *edits)
{
    Py_ssize_t pos = 0;
    PyObject *key, *v;
    while (PyDict_Next(edits, &pos, &key, &v)) {
        Py_ssize_t i = PyLong_AsSsize_t(key);
        PyObject *old = e->values[i];
        if (old == v)
            continue;
        if (Py_TYPE(old) == Py_TYPE(v)) {
            int same = PyObject_RichCompareBool(old, v, Py_EQ);
            if (same < 0)
                return -1;
            if (same)
                continue;
        }
        Py_SETREF(e->values[i], Py_NewRef(v));
        if (e->inputs && e->inputs[i].users)
            invalidate(&e->inputs[i]);
    }
    return 0;
}

static PyObject *apply(PyObject *self, PyObject *const *args,
                       Py_ssize_t nargs, PyObject *names)
{
    Engine *e = (Engine *)self;
    if (e->busy || !e->compute) {
        PyErr_SetString(PyExc_RuntimeError, "query engine already in use");
        return NULL;
    }
    PyObject *parsed[2];
    if (nargs != 2 || names) {
        static const char *const params[] = {"edits", "requests"};
        if (unpack(args, nargs, names, params, 2, parsed) < 0)
            return NULL;
        args = parsed;
    }
    PyObject *edits = args[0], *requests = args[1];
    if (!PyDict_CheckExact(edits) || !PyTuple_CheckExact(requests)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain dict of edits and a plain tuple of requests");
        return NULL;
    }
    Py_ssize_t n = PyTuple_GET_SIZE(requests);
    Request local[SHORT_BATCH], *items = local;
    if (n > SHORT_BATCH) {
        if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(*items))
            return PyErr_NoMemory();
        items = PyMem_Malloc((size_t)n * sizeof(*items));
        if (!items)
            return PyErr_NoMemory();
    }
    e->busy = 1;
    e->failed = 0;
    PyObject *out = NULL;
    Py_ssize_t ready = validate(e, edits, requests, items);
    if (ready < 0)
        goto done;
    if ((PyDict_Size(edits) && commit(e, edits) < 0) ||
        (n && !e->table && open_cache(e) < 0))
        goto failed;

    /* A second pass builds a complete tuple without calling Python while
       the tuple contains uninitialized slots. No edits occur in between. */
    for (Py_ssize_t j = ready; j < n; ++j) {
        Py_ssize_t id = items[j].id;
        Entry *cell = &e->table[id];
        if (!cell->answer &&
            compute_miss(e, cell, id, PyTuple_GET_ITEM(requests, j)) < 0)
            goto failed;
        items[j].answer = cell->answer;
    }
    out = PyTuple_New(n);
    if (!out)
        goto failed;
    for (Py_ssize_t j = 0; j < n; ++j)
        PyTuple_SET_ITEM(out, j, Py_NewRef(items[j].answer));
    goto done;
failed:
    /* A miss may have partially staged edges or completed child results.
       Retain committed inputs, but never expose an incomplete cache. */
    drop_cache(e);
done:
    if (e->thread)
        disconnect(e);
    if (items != local)
        PyMem_Free(items);
    e->busy = 0;
    return out;
}

static PyObject *reset(PyObject *self, PyObject *unused)
{
    (void)unused;
    Engine *e = (Engine *)self;
    if (e->busy || !e->compute) {
        PyErr_SetString(PyExc_RuntimeError, "query engine already in use");
        return NULL;
    }
    drop_cache(e);
    Py_RETURN_NONE;
}

static int visit_engine(PyObject *self, visitproc visit, void *arg)
{
    Engine *e = (Engine *)self;
    Py_VISIT(e->compute);
    Py_VISIT(e->reader);
    Py_VISIT(e->asker);
    /* The only other owners are exact non-container scalar references. */
    return 0;
}

static int release_engine(PyObject *self)
{
    Engine *e = (Engine *)self;
    e->busy = 1;
    disconnect(e);
    drop_cache(e);
    Py_CLEAR(e->reader);
    Py_CLEAR(e->asker);
    if (e->values) {
        for (Py_ssize_t i = 0; i < e->size; ++i)
            Py_DECREF(e->values[i]);
        PyMem_Free(e->values);
        e->values = NULL;
    }
    Py_CLEAR(e->compute);
    return 0;
}

static void destroy_engine(PyObject *self)
{
    PyObject_GC_UnTrack(self);
    if (((Engine *)self)->weakrefs)
        PyObject_ClearWeakRefs(self);
    release_engine(self);
    PyObject_GC_Del(self);
}

static PyMethodDef methods[] = {
    {"apply", (PyCFunction)(void (*)(void))apply, METH_FASTCALL | METH_KEYWORDS,
     "Commit validated edits and return all ordered answers."},
    {"clear", reset, METH_NOARGS, "Discard cached work and keep the current inputs."},
    {NULL, NULL, 0, NULL}
};

static PyTypeObject engine_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_fastqueries.Engine",
    .tp_basicsize = sizeof(Engine),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_weaklistoffset = offsetof(Engine, weakrefs),
    .tp_traverse = visit_engine,
    .tp_clear = release_engine,
    .tp_dealloc = destroy_engine,
    .tp_methods = methods,
};

static PyTypeObject callback_type = {
    PyVarObject_HEAD_INIT(NULL, 0)
    .tp_name = "_fastqueries.Callback",
    .tp_basicsize = sizeof(Callback),
    .tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_VECTORCALL | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .tp_vectorcall_offset = offsetof(Callback, call),
    .tp_call = PyVectorcall_Call,
};

static PyObject *make(PyObject *module, PyObject *const *args,
                      Py_ssize_t nargs, PyObject *names)
{
    (void)module;
    PyObject *parsed[3];
    if (nargs != 3 || names) {
        static const char *const params[] = {"initial", "count", "compute"};
        if (unpack(args, nargs, names, params, 3, parsed) < 0)
            return NULL;
        args = parsed;
    }
    PyObject *initial = args[0], *count = args[1], *compute = args[2];
    if (!PyTuple_CheckExact(initial) || !PyLong_CheckExact(count)) {
        PyErr_SetString(PyExc_TypeError, "expected a plain tuple and plain integer question count");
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
    for (Py_ssize_t i = 0; i < size; ++i)
        if (scalar(PyTuple_GET_ITEM(initial, i)) < 0)
            return NULL;
    if (overflow || n > PY_SSIZE_T_MAX) {
        PyErr_SetString(PyExc_OverflowError, "question count is too large");
        return NULL;
    }
    if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(Entry) ||
        (size_t)size > (size_t)PY_SSIZE_T_MAX / sizeof(Source) ||
        (size_t)size > (size_t)PY_SSIZE_T_MAX / sizeof(PyObject *))
        return PyErr_NoMemory();

    Engine *e = PyObject_GC_New(Engine, &engine_type);
    if (!e)
        return NULL;
    memset((char *)e + offsetof(Engine, compute), 0, sizeof(*e) - offsetof(Engine, compute));
    e->values = size ? PyMem_Malloc((size_t)size * sizeof(PyObject *)) : NULL;
    if (size && !e->values) {
        PyObject_GC_Del(e);
        return PyErr_NoMemory();
    }
    for (Py_ssize_t i = 0; i < size; ++i)
        e->values[i] = Py_NewRef(PyTuple_GET_ITEM(initial, i));
    e->size = size;
    e->count = (Py_ssize_t)n;
    e->compute = Py_NewRef(compute);
    PyObject_GC_Track(e);
    return (PyObject *)e;
}

static PyMethodDef functions[] = {
    {"make", (PyCFunction)(void (*)(void))make, METH_FASTCALL | METH_KEYWORDS,
     "Create a checked nested-query engine from initial inputs, count and compute."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fastqueries",
    .m_doc = "Checked incremental evaluation of nested scalar questions.",
    .m_size = 0,
    .m_methods = functions,
};

PyMODINIT_FUNC PyInit__fastqueries(void)
{
    if (PyType_Ready(&callback_type) < 0 || PyType_Ready(&engine_type) < 0)
        return NULL;
    return PyModule_Create(&module);
}
