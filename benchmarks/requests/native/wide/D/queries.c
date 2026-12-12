/* Checked nested queries with sparse-to-direct allocation. Derived from
   benchmarks/requests/native/masked/queries.c. GIL CPython 3.10+. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fastqueries requires regular GIL-enabled CPython 3.10+"
#endif

enum { MAX_DEPTH = 24, WORDS = 16, LANES = WORDS * 64, SHORT_BATCH = 32 };

typedef struct Entry Entry;
typedef struct Engine Engine;

/* Keep the original constructor's address-space guard even though no
   allocation needs space for all of these cells anymore. */
typedef struct {
    PyObject *answer;
    Entry *next;
    uint64_t stamp;
    unsigned height;
    uint64_t mask[];
} OriginalEntry;

/* Only the index moves. Recursive computations can extend the cache while
   callers still have pointers to their own masks on the C stack. */
struct Entry {
    PyObject *answer;
    uint64_t stamp;
    unsigned height;
    uint64_t mask[];
};

typedef struct Block {
    _Alignas(Entry) struct Block *previous;
    unsigned used, capacity;
} Block;

_Static_assert(sizeof(Block) % _Alignof(Entry) == 0 &&
               sizeof(uint64_t) % _Alignof(Entry) == 0, "unaligned entry stride");

typedef struct {
    Py_ssize_t id;
    Entry *cell;
} Slot;

typedef union {
    Py_ssize_t id;
    PyObject *answer;  /* Borrowed, until tuple assembly or a failed batch. */
} Request;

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
    Block *blocks;
    size_t used, capacity; /* Initialized cells and sparse slot count. */
    Slot *slots;           /* Power-of-two index until direct is cheaper. */
    Entry **direct;        /* At most one of the two indexes is active. */
    uint64_t epoch;
    uint64_t recent[WORDS];
    uint64_t *last;       /* Last change of each folded input bit. */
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

static inline Entry *block_entry(Block *block, unsigned i, size_t stride)
{
    return (Entry *)((unsigned char *)block + sizeof(*block) + i * stride);
}

static void drop_cache(Engine *e)
{
    if (!e->slots && !e->direct)
        return;
    /* Walk only initialized cells. A failed nested query can leave a cell
       without an answer, including in an older block. */
    while (e->blocks) {
        Block *block = e->blocks;
        e->blocks = block->previous;
        for (unsigned i = 0; i < block->used; ++i)
            Py_XDECREF(block_entry(block, i, e->stride)->answer);
        PyMem_Free(block);
    }
    PyMem_Free(e->slots);
    PyMem_Free(e->direct);
    PyMem_Free(e->last);
    e->slots = NULL;
    e->direct = NULL;
    e->last = NULL;
    e->used = e->capacity = 0;
    e->epoch = 0;
    memset(e->recent, 0, sizeof(e->recent));
}

/* Geometric startup limits slack for small caches. Cap the size of each
   later block so even a large sparse cache has at most 63 unused cells. */
static Entry *new_cell(Engine *e)
{
    Block *block = e->blocks;
    if (!block || block->used == block->capacity) {
        unsigned n = block ? block->capacity * 2 : 1;
        if (n > 64)
            n = 64;
        size_t left = (size_t)e->count - e->used;
        if (left < n)
            n = (unsigned)left;
        /* n is in [1, 64] and stride has at most 16 mask words. */
        block = PyMem_Malloc(sizeof(*block) + n * e->stride);
        if (!block) {
            PyErr_NoMemory();
            return NULL;
        }
        block->previous = e->blocks;
        block->used = 0;
        block->capacity = n;
        e->blocks = block;
    }
    Entry *cell = block_entry(block, block->used++, e->stride);
    cell->answer = NULL;  /* Other fields are set on the first miss. */
    ++e->used;
    return cell;
}

/* Mix high and low ID bits before masking. Equality uses the whole ID.
   No deletion occurs, and there is always at least one empty slot. */
static inline Slot *probe(Slot *slots, size_t capacity, Py_ssize_t id)
{
    uint64_t h = (uint64_t)id;
    h ^= h >> 32;
    h *= UINT64_C(0x9e3779b97f4a7c15);
    h ^= h >> 32;
    size_t i = (size_t)h & (capacity - 1);
    while (slots[i].cell && slots[i].id != id)
        i = (i + 1) & (capacity - 1);
    return slots + i;
}

/* A sparse index doubles at two-thirds occupancy. Buy a direct pointer
   array instead as soon as it costs no more than the proposed index.
   The constructor bounds count * sizeof(Entry *). The old allocation fits
   in PY_SSIZE_T_MAX, so doubling its slot count fits in size_t. */
static int grow_index(Engine *e)
{
    size_t n = (size_t)e->count;
    size_t capacity = e->capacity ? e->capacity * 2 : 8;
    Slot *old = e->slots;
    if (capacity > (size_t)PY_SSIZE_T_MAX / sizeof(Slot) ||
        capacity * sizeof(Slot) >= n * sizeof(Entry *)) {
        Entry **direct = PyMem_Calloc(n, sizeof(*direct));
        if (!direct)
            goto failed;
        for (size_t i = 0; i < e->capacity; ++i)
            if (old[i].cell)
                direct[old[i].id] = old[i].cell;
        e->direct = direct;
        e->slots = NULL;
        e->capacity = 0;
    } else {
        Slot *slots = PyMem_Calloc(capacity, sizeof(*slots));
        if (!slots)
            goto failed;
        for (size_t i = 0; i < e->capacity; ++i)
            if (old[i].cell)
                *probe(slots, capacity, old[i].id) = old[i];
        e->slots = slots;
        e->capacity = capacity;
    }
    PyMem_Free(old);
    return 0;
failed:
    PyErr_NoMemory();
    return -1;
}

/* Return the address of an index slot. Never keep this address across
   another lookup, since a nested query might replace the entire index. */
static inline Entry **locate(Engine *e, Py_ssize_t id)
{
    if (e->direct)
        return e->direct + id;

    Slot *slot = NULL;
    if (e->slots) {
        slot = probe(e->slots, e->capacity, id);
        if (slot->cell)
            return &slot->cell;
    }
    if (!slot || e->used >= e->capacity * 2 / 3) {
        if (grow_index(e) < 0)
            return NULL;
        if (e->direct)
            return e->direct + id;
        slot = probe(e->slots, e->capacity, id);
    }
    slot->id = id;
    return &slot->cell;
}

static inline Entry *entry(Engine *e, Py_ssize_t id)
{
    Entry **link = locate(e, id);
    if (!link)
        return NULL;
    if (!*link)
        *link = new_cell(e);
    return *link;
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

/* A one-epoch gap needs just a mask intersection. After a longer absence
   check the exact last-write epochs for the lanes this answer actually used. */
static inline int fresh(Engine *e, Entry *cell)
{
    if (!cell->answer)
        return 0;
    if (cell->stamp == e->epoch)
        return 1;
    for (unsigned i = 0; i < e->words; ++i)
        if (cell->mask[i] & e->recent[i])
            return 0;
    if (cell->stamp + 1 != e->epoch) {
        for (unsigned i = 0; i < e->words; ++i) {
            uint64_t bits = cell->mask[i];
            while (bits) {
                if (e->last[64 * i + low_bit(bits)] > cell->stamp)
                    return 0;
                bits &= bits - 1;
            }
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
    unsigned lane = (unsigned)i & (LANES - 1);
    e->frame->cell->mask[lane >> 6] |= UINT64_C(1) << (lane & 63);
    return Py_NewRef(e->values[i]);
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
    if (!child || (!fresh(e, child) && compute_miss(e, child, id, q) < 0))
        goto failed;
    if (parent->depth + child->height > MAX_DEPTH)
        goto too_deep;

    /* Incorporate the entire child's path even on a hit. Distinct live cells
       cannot alias, because every recursive question has a smaller index. */
    Entry *outer = parent->cell;
    if (child->height >= outer->height)
        outer->height = child->height + 1;
    for (unsigned i = 0; i < e->words; ++i)
        outer->mask[i] |= child->mask[i];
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
    Py_XSETREF(cell->answer, answer);
    cell->stamp = e->epoch;
    return 0;
}

static int validate(Engine *e, PyObject *edits, PyObject *requests, Request *items)
{
    Py_ssize_t pos = 0;
    PyObject *key, *v;
    while (PyDict_Next(edits, &pos, &key, &v)) {
        if (index_of(key, e->size) < 0 || scalar(v) < 0)
            return -1;
    }
    for (Py_ssize_t j = 0; j < PyTuple_GET_SIZE(requests); ++j) {
        items[j].id = index_of(PyTuple_GET_ITEM(requests, j), e->count);
        if (items[j].id < 0)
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
        if (!e->used)
            continue;
        if (!changed) {
            if (e->epoch == UINT64_MAX) {
                drop_cache(e);
                continue;
            }
            /* No lane history is needed before the first effective edit
               to an engine with cached work. Defer reporting allocation
               failure until all validated edits have been committed. */
            if (!e->last)
                e->last = PyMem_Calloc(e->words * 64, sizeof(*e->last));
            ++e->epoch;
            changed = 1;
            memset(e->recent, 0, e->words * sizeof(uint64_t));
        }
        unsigned lane = (unsigned)i & (LANES - 1);
        if (e->last)
            e->last[lane] = e->epoch;
        e->recent[lane >> 6] |= UINT64_C(1) << (lane & 63);
    }
    if (changed && !e->last) {
        PyErr_NoMemory();
        return -1;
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
    if (validate(e, edits, requests, items) < 0)
        goto done;
    if (commit(e, edits) < 0)
        goto failed;

    /* A second pass builds a complete tuple without calling Python while
       the tuple contains uninitialized slots. No edits occur in between. */
    for (Py_ssize_t j = 0; j < n; ++j) {
        Py_ssize_t id = items[j].id;
        Entry *cell = entry(e, id);
        if (!cell || (!fresh(e, cell) &&
                      compute_miss(e, cell, id, PyTuple_GET_ITEM(requests, j)) < 0))
            goto failed;
        /* Within a batch these answers stay fresh and owned by the cache.
           Reuse the ID scratch for pointers to avoid a second lookup. */
        items[j].answer = cell->answer;
    }
    out = PyTuple_New(n);
    if (!out)
        goto failed;
    for (Py_ssize_t j = 0; j < n; ++j)
        PyTuple_SET_ITEM(out, j, Py_NewRef(items[j].answer));
    goto done;
failed:
    /* A miss may already have replaced masks or completed child results.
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
    unsigned words = size > LANES ? WORDS : size ? (unsigned)(size + 63) / 64 : 1;
    size_t stride = sizeof(Entry) + words * sizeof(uint64_t);
    size_t legacy = sizeof(OriginalEntry) + words * sizeof(uint64_t);
    if ((size_t)n > (size_t)PY_SSIZE_T_MAX / legacy ||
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
