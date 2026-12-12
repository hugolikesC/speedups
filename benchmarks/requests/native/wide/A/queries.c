/* Grouped input projections for checked incremental queries.
   Based on benchmarks/requests/native/masked/queries.c.
   Standard, GIL-enabled CPython 3.10+. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastqueries requires regular GIL-enabled CPython 3.10+"
#endif

/* Up to 1,024 inputs use an exact bit set. Above that, keep all 1,024
   offset bits and add 16 page bits for each of 16 groups of offsets. */
enum {
    MAX_DEPTH = 24, SHORT_BATCH = 32,
    WORDS = 16, LANES = WORDS * 64, TAGS = 16,
    WIDE_WORDS = WORDS + WORDS * TAGS / 64,
    GROUP_LAST = WIDE_WORDS * 64
};

typedef struct Entry Entry;
typedef struct Engine Engine;

/* Entries occupy a fixed stride chosen at construction. Only cells that have
   ever held an answer are linked, so releasing a sparse table is inexpensive. */
struct Entry {
    PyObject *answer;
    Entry *next;
    uint64_t stamp;
    unsigned height;
    unsigned groups;     /* Occupied offset words, used only in wide mode. */
    uint64_t mask[];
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
} Frame;

struct Engine {
    PyObject_HEAD
    PyObject *compute;
    PyObject *weakrefs;
    PyObject **values;
    Py_ssize_t size, count;
    size_t stride;
    unsigned words;
    unsigned char *table;
    Entry *live;
    uint64_t epoch;
    uint64_t recent[WIDE_WORDS];
    uint64_t *last;      /* Last change per bit, then per group in wide mode. */
    unsigned recent_groups;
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

static void drop_cache(Engine *e)
{
    for (Entry *cell = e->live; cell; cell = cell->next)
        Py_DECREF(cell->answer);
    e->live = NULL;
    PyMem_Free(e->table);
    PyMem_Free(e->last);
    e->table = NULL;
    e->last = NULL;
    e->epoch = 0;
    e->recent_groups = 0;
    memset(e->recent, 0, sizeof(e->recent));
}

static int open_cache(Engine *e)
{
    /* Called after validation with at least one request, hence count > 0. */
    e->table = PyMem_Calloc((size_t)e->count, e->stride);
    unsigned clocks = e->words > WORDS ? GROUP_LAST + WORDS : e->words * 64;
    e->last = PyMem_Calloc(clocks, sizeof(*e->last));
    if (!e->table || !e->last) {
        PyErr_NoMemory();
        return -1;
    }
    return 0;
}

static inline Entry *entry(Engine *e, Py_ssize_t q)
{
    return (Entry *)(e->table + (size_t)q * e->stride);
}

static inline unsigned low_bit(uint64_t v)
{
#if defined(__GNUC__) || defined(__clang__)
    return (unsigned)__builtin_ctzll(v);
#else
    unsigned n = 0;
    while (!(v & 1)) {
        ++n;
        v >>= 1;
    }
    return n;
#endif
}

/* A page is 1,024 inputs. Fold every hexadecimal digit of the page
   number into its tag. Pages 0..15 already have distinct tags. */
static inline unsigned page_tag(Py_ssize_t i)
{
    uint64_t page = (uint64_t)i >> 10;
    if (page >= TAGS) {
        page ^= page >> 32;
        page ^= page >> 16;
        page ^= page >> 8;
        page ^= page >> 4;
    }
    return (unsigned)page & (TAGS - 1);
}

/* Shared by read and commit. A null last pointer denotes a read. For
   wide tables, XOR the three nibbles of the offset to spread consecutive
   and regularly spaced inputs. The column keeps its high six bits, so
   (group, column) still identifies every 10-bit offset uniquely. */
static inline void mark(Engine *e, Py_ssize_t i, uint64_t *mask,
                        unsigned *groups, uint64_t *last)
{
    unsigned lane = (unsigned)i;
    if (e->words > WORDS) {
        unsigned column = (lane & (LANES - 1)) >> 4;
        unsigned group = (lane ^ column ^ (column >> 4)) & (WORDS - 1);
        unsigned flag = 1u << group;
        lane = 64 * group + column;
        unsigned tag = LANES + TAGS * group + page_tag(i);
        mask[tag >> 6] |= UINT64_C(1) << (tag & 63);
        if (last) {
            last[tag] = e->epoch;
            if (!(*groups & flag))
                last[GROUP_LAST + group] = e->epoch;
        }
        *groups |= flag;
    }
    mask[lane >> 6] |= UINT64_C(1) << (lane & 63);
    if (last)
        last[lane] = e->epoch;
}

/* Four independent groups share each page-mask word. */
static inline uint64_t tags(const uint64_t *mask, unsigned group)
{
    return (mask[WORDS + (group >> 2)] >> (TAGS * (group & 3))) & UINT64_C(0xffff);
}

static inline int newer(const uint64_t *last, uint64_t bits, uint64_t stamp)
{
    while (bits) {
        if (last[low_bit(bits)] > stamp)
            return 1;
        bits &= bits - 1;
    }
    return 0;
}

/* A real dependency change must hit BOTH projections in the SAME group.
   After a long absence either hit may be older than the latest batch.
   The two last-write epochs do not need to equal one another. */
static int wide_conflict(const Engine *e, const Entry *cell)
{
    unsigned groups = cell->groups;
    uint64_t stamp = cell->stamp;
    if (stamp + 1 == e->epoch) {
        groups &= e->recent_groups;
        while (groups) {
            unsigned g = low_bit(groups);
            if ((cell->mask[g] & e->recent[g]) &&
                (tags(cell->mask, g) & tags(e->recent, g)))
                return 1;
            groups &= groups - 1;
        }
        return 0;
    }
    while (groups) {
        unsigned g = low_bit(groups);
        groups &= groups - 1;
        if (e->last[GROUP_LAST + g] <= stamp)
            continue;
        uint64_t columns = cell->mask[g];
        if (!(columns & e->recent[g]) &&
            !newer(e->last + 64 * g, columns, stamp))
            continue;
        uint64_t pages = tags(cell->mask, g);
        if ((pages & tags(e->recent, g)) ||
            newer(e->last + LANES + TAGS * g, pages, stamp))
            return 1;
    }
    return 0;
}

static inline int fresh(const Engine *e, Entry *cell)
{
    if (!cell->answer)
        return 0;
    if (cell->stamp == e->epoch)
        return 1;
    if (e->words > WORDS) {
        if (wide_conflict(e, cell))
            return 0;
    } else {
        for (unsigned i = 0; i < e->words; ++i)
            if (cell->mask[i] & e->recent[i])
                return 0;
        if (cell->stamp + 1 != e->epoch) {
            for (unsigned i = 0; i < e->words; ++i)
                if (newer(e->last + 64 * i, cell->mask[i], cell->stamp))
                    return 0;
        }
    }
    cell->stamp = e->epoch;
    return 1;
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
    if (i < 0) {
        e->failed = 1;
        return NULL;
    }
    Entry *cell = e->frame->cell;
    mark(e, i, cell->mask, &cell->groups, NULL);
    return Py_NewRef(e->values[i]);
}

/* A single-group child contributes just two words. A more general
   union uses a fixed linear pass over all 20 words on a wide table.
   Strictly decreasing question numbers keep the two cells distinct. */
static inline void inherit(Entry *restrict outer, const Entry *restrict child,
                           unsigned words)
{
    if (words > WORDS) {
        unsigned groups = child->groups;
        if (!groups)
            return;
        outer->groups |= groups;
        if (!(groups & (groups - 1))) {
            unsigned g = low_bit(groups);
            unsigned packed = WORDS + (g >> 2);
            outer->mask[g] |= child->mask[g];
            outer->mask[packed] |= child->mask[packed];
            return;
        }
        words = WIDE_WORDS;
    }
    for (unsigned i = 0; i < words; ++i)
        outer->mask[i] |= child->mask[i];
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
    Entry *child = entry(e, id);
    if (!fresh(e, child) && compute_miss(e, child, id, q) < 0)
        goto failed;
    if (parent->depth + child->height > MAX_DEPTH)
        goto too_deep;

    /* Incorporate the entire child's path even on a hit. Distinct live cells
       cannot alias, because every recursive question has a smaller index. */
    Entry *outer = parent->cell;
    if (child->height >= outer->height)
        outer->height = child->height + 1;
    inherit(outer, child, e->words);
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
    Frame frame = {id, cell, prior ? prior->depth + 1 : 1};
    cell->height = 1;
    cell->groups = 0;
    /* New cells are zero-filled. A failed computation drops the table. */
    if (cell->answer)
        memset(cell->mask, 0, e->words * sizeof(uint64_t));
    PyObject *args[] = {q, (PyObject *)e->reader, (PyObject *)e->asker};
    e->frame = &frame;
    PyObject *answer = PyObject_Vectorcall(e->compute, args, 3, NULL);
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
    if (!cell->answer) {
        cell->next = e->live;
        e->live = cell;
    }
    Py_XSETREF(cell->answer, answer);
    cell->stamp = e->epoch;
    return 0;
}

static int validate(Engine *e, PyObject *edits, PyObject *requests, Py_ssize_t *ids)
{
    Py_ssize_t pos = 0;
    PyObject *key, *v;
    while (PyDict_Next(edits, &pos, &key, &v)) {
        if (index_of(key, e->size) < 0 || scalar(v) < 0)
            return -1;
    }
    for (Py_ssize_t j = 0; j < PyTuple_GET_SIZE(requests); ++j) {
        ids[j] = index_of(PyTuple_GET_ITEM(requests, j), e->count);
        if (ids[j] < 0)
            return -1;
    }
    return 0;
}

/* Only exact immutable scalars pass validation. There is no callback
   between validation and the end of the dict traversal. */
static int commit(Engine *e, PyObject *edits)
{
    int changed = 0;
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
        if (!e->table)
            continue;
        if (!changed) {
            if (e->epoch == UINT64_MAX) {
                drop_cache(e);
                continue;
            }
            ++e->epoch;
            changed = 1;
            e->recent_groups = 0;
            memset(e->recent, 0, e->words * sizeof(uint64_t));
        }
        mark(e, i, e->recent, &e->recent_groups, e->last);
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
    Py_ssize_t n = PyTuple_GET_SIZE(requests), local[SHORT_BATCH];
    Py_ssize_t *ids = local;
    if (n > SHORT_BATCH) {
        if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(*ids))
            return PyErr_NoMemory();
        ids = PyMem_Malloc((size_t)n * sizeof(*ids));
        if (!ids)
            return PyErr_NoMemory();
    }
    e->busy = 1;
    e->failed = 0;
    PyObject *out = NULL;
    if (validate(e, edits, requests, ids) < 0)
        goto done;
    if (commit(e, edits) < 0 || (n && !e->table && open_cache(e) < 0))
        goto failed;

    /* A second pass builds a complete tuple without calling Python while
       the tuple contains uninitialized slots. No edits occur in between. */
    for (Py_ssize_t j = 0; j < n; ++j) {
        Entry *cell = entry(e, ids[j]);
        if (!fresh(e, cell) &&
            compute_miss(e, cell, ids[j], PyTuple_GET_ITEM(requests, j)) < 0)
            goto failed;
    }
    out = PyTuple_New(n);
    if (!out)
        goto failed;
    for (Py_ssize_t j = 0; j < n; ++j)
        PyTuple_SET_ITEM(out, j, Py_NewRef(entry(e, ids[j])->answer));
    goto done;
failed:
    /* A miss may already have replaced masks or completed child results.
       Retain committed inputs, but never expose an incomplete cache. */
    drop_cache(e);
done:
    if (e->thread)
        disconnect(e);
    if (ids != local)
        PyMem_Free(ids);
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
    unsigned words = size > LANES ? WIDE_WORDS : size ? (unsigned)(size + 63) / 64 : 1;
    size_t stride = sizeof(Entry) + words * sizeof(uint64_t);
    if ((size_t)n > (size_t)PY_SSIZE_T_MAX / stride ||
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
    e->words = words;
    e->stride = stride;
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
