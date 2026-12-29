/* Fused score -> post -> optional position ranking on exact Python ints.
   C11, public full CPython API. Each module has its own two heap types. */
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <stddef.h>
#include <stdint.h>

#if PY_VERSION_HEX < 0x030A0000 || defined(Py_GIL_DISABLED)
#error "_fused requires regular GIL-enabled CPython 3.10+"
#endif
#if PY_VERSION_HEX < 0x030C0000
#include <structmember.h>
#define Py_T_PYSSIZET T_PYSSIZET
#define Py_READONLY READONLY
#endif

typedef Py_ssize_t Size;
typedef struct {
    PyObject *table, *ring;       /* dict and list own their references */
    Size head;
} Cache;

typedef struct {
    PyObject_HEAD
    PyObject *score, *post, *reader_type;
    PyObject *names;              /* field name -> fixed index. NULL in plain mode */
    PyObject **values;            /* owned exact integers */
    Size fields, k, capacity;
    Cache source, downstream;
    PyObject *previous_items, *previous_reply;
    Size inputs, evaluations, posts;
    int busy, has_frame, replayed, adaptive, bypassed;
} Program;

typedef struct First First;

typedef struct {
    First *job;                   /* non-NULL only for a single first() call */
    PyObject *source, *downstream; /* pending admissions, including within-frame hits */
    Size evaluations, posts;
    int direct;
} Frame;

typedef struct {
    Size index;
    PyObject *old;                /* takes ownership during the transaction */
} Undo;

typedef struct {
    Program *program;
    PyThreadState *thread;
    PyObject *first;              /* first read index, borrowed from program->names */
    PyObject *deps;               /* owned dict only when multiple fields were read */
    int failed, direct;
    uint64_t bits;               /* field observations for a first() job */
} View;

typedef struct {
    PyObject_HEAD
    vectorcallfunc call;
    View *view;                   /* non-NULL for the duration of just one score */
} Reader;

typedef struct {
    PyObject *program_type, *reader_type;
} ModuleState;

enum { SHORT = 32, FIRST_READ = 2 };

static int integer(PyObject *value, const char *what)
{
    if (PyLong_CheckExact(value)) return 0;
    PyErr_Format(PyExc_TypeError, "%s must be a plain int", what);
    return -1;
}

static int limit(PyObject *value, int positive, Size *result)
{
    if (integer(value, positive ? "k" : "capacity") < 0) return -1;
    int overflow = 0;
    long long n = PyLong_AsLongLongAndOverflow(value, &overflow);
    if (n == -1 && PyErr_Occurred()) return -1;
    if (overflow < 0 || (!overflow && n < positive)) {
        PyErr_SetString(PyExc_ValueError, positive ? "k must be positive"
                                                 : "capacity must be nonnegative");
        return -1;
    }
    if (overflow || n > PY_SSIZE_T_MAX) {
        if (positive) {
            PyErr_SetString(PyExc_ValueError, "k exceeds any possible frame length");
            return -1;
        }
        *result = PY_SSIZE_T_MAX;  /* no Python dict can exceed this limit */
    } else {
        *result = (Size)n;
    }
    return 0;
}

static int field_name(PyObject *name)
{
    if (!PyUnicode_CheckExact(name)) {
        PyErr_SetString(PyExc_TypeError, "field names must be plain strings");
        return -1;
    }
    Size length = PyUnicode_GetLength(name);
    if (length < 0) return -1;
    if (length) return 0;
    PyErr_SetString(PyExc_ValueError, "field names must be nonempty");
    return -1;
}

static PyObject *field_index(Program *p, PyObject *name)
{
    if (field_name(name) < 0) return NULL;
    PyObject *id = p->names ? PyDict_GetItemWithError(p->names, name) : NULL;
    if (!id && !PyErr_Occurred()) PyErr_SetObject(PyExc_KeyError, name);
    return id;
}

/* No caller-owned dict is retained. Every field name and value is immutable. */
static int init_fields(Program *p, PyObject *initial)
{
    if (initial == Py_None) return 0;
    if (!PyDict_CheckExact(initial)) {
        PyErr_SetString(PyExc_TypeError, "initial must be a plain dict or None");
        return -1;
    }
    p->names = PyDict_New();
    if (!p->names) return -1;
    Size count = PyDict_Size(initial);
    if (!count) return 0;
    if ((size_t)count > (size_t)PY_SSIZE_T_MAX / sizeof(*p->values)) goto memory;
    p->values = PyMem_Malloc((size_t)count * sizeof(*p->values));
    if (!p->values) goto memory;
    PyObject *name, *value;
    Size pos = 0;
    while (PyDict_Next(initial, &pos, &name, &value)) {
        if (field_name(name) < 0 || integer(value, "field value") < 0) return -1;
        if (p->fields >= count) {
            PyErr_SetString(PyExc_RuntimeError, "initial changed during construction");
            return -1;
        }
        PyObject *id = PyLong_FromSsize_t(p->fields);
        if (!id) return -1;
        int ok = PyDict_SetItem(p->names, name, id);
        Py_DECREF(id);
        if (ok < 0) return -1;
        p->values[p->fields++] = Py_NewRef(value);
    }
    return 0;
memory:
    PyErr_NoMemory();
    return -1;
}

static int stage_fields(Program *p, PyObject *changes, Undo *undo, Size space, Size *used)
{
    PyObject *name, *value;
    Size pos = 0;
    while (PyDict_Next(changes, &pos, &name, &value)) {
        PyObject *id = field_index(p, name);
        if (!id || integer(value, "field value") < 0) return -1;
        Size index = PyLong_AsSsize_t(id);
        if (index < 0) return -1;
        PyObject *previous = p->values[index];
        if (previous == value) continue;
        int same = PyObject_RichCompareBool(previous, value, Py_EQ);
        if (same < 0) return -1;
        if (same) continue;
        if (*used >= space) {
            PyErr_SetString(PyExc_RuntimeError, "changes modified during validation");
            return -1;
        }
        undo[(*used)++] = (Undo){index, previous};
        p->values[index] = Py_NewRef(value);
    }
    return 0;
}

static void finish_fields(Program *p, Undo *undo, Size used, int success)
{
    while (used) {
        Undo item = undo[--used];
        if (success) Py_DECREF(item.old);
        else Py_SETREF(p->values[item.index], item.old);
    }
}

/* A read handle never owns the program. Revoke its only stack pointer
   immediately after the callback, including on failure. Escaped handles
   are never reactivated, even for a later key in the very same batch. */
static PyObject *read_field(PyObject *self, PyObject *const *args,
                            size_t nargsf, PyObject *names)
{
    View *v = ((Reader *)self)->view;
    if (!v || v->thread != PyThreadState_Get()) {
        PyErr_SetString(PyExc_RuntimeError, "read is only valid inside its score callback");
        return NULL;
    }
    if (v->failed) {
        PyErr_SetString(PyExc_RuntimeError, "an earlier read failed");
        return NULL;
    }
    Size n = PyVectorcall_NARGS(nargsf);
    Size kw = names ? PyTuple_GET_SIZE(names) : 0;
    if (!(n == 1 && !kw) && !(n == 0 && kw == 1 &&
            PyUnicode_CheckExact(PyTuple_GET_ITEM(names, 0)) &&
            PyUnicode_CompareWithASCIIString(PyTuple_GET_ITEM(names, 0), "field_name") == 0)) {
        /* Argument binding fails before a read, as in Python. */
        PyErr_SetString(PyExc_TypeError, "read expects a single field name");
        return NULL;
    }
    Program *p = v->program;
    PyObject *id = field_index(p, args[0]);
    if (!id) goto failed;
    Size index = PyLong_AsSsize_t(id);
    if (index < 0) goto failed;
    PyObject *value = p->values[index];
    if (v->direct == FIRST_READ) {
        v->bits |= UINT64_C(1) << (index & 63);
    } else if (!v->direct) {
        if (!v->first) v->first = id;
        else if (v->first != id) {
            if (!v->deps) {
                v->deps = PyDict_New();
                if (!v->deps) goto failed;
                Size first = PyLong_AsSsize_t(v->first);
                if (first < 0 || PyDict_SetItem(v->deps, v->first, p->values[first]) < 0)
                    goto failed;
            }
            if (PyDict_SetItem(v->deps, id, value) < 0) goto failed;
        }
    }
    return Py_NewRef(value);
failed:
    v->failed = 1;
    return NULL;
}

static PyObject *watched_score(Program *p, PyObject *key, View *view, Reader **spare)
{
    Reader *reader = spare && *spare ? *spare :
                     PyObject_New(Reader, (PyTypeObject *)p->reader_type);
    if (!reader) return NULL;
    view->program = p;
    view->thread = PyThreadState_Get();
    reader->call = read_field;
    reader->view = view;
    PyObject *args[] = {key, (PyObject *)reader};
    PyObject *raw = PyObject_Vectorcall(p->score, args, 2, NULL);
    reader->view = NULL;
    /* A non-escaping shell can be reused inside a first() job. If any
       reference escaped, discard our own and leave it revoked forever. */
    if (spare && Py_REFCNT(reader) == 1) *spare = reader;
    else {
        if (spare) *spare = NULL;
        Py_DECREF(reader);
    }
    if (raw && view->failed) {
        Py_DECREF(raw);
        PyErr_SetString(PyExc_RuntimeError, "score suppressed an invalid read");
        return NULL;
    }
    return raw;
}

static void reader_dealloc(PyObject *self)
{
    PyTypeObject *type = Py_TYPE(self);
    PyObject_Free(self);
    Py_DECREF(type);
}

static PyMemberDef reader_members[] = {
    {"__vectorcalloffset__", Py_T_PYSSIZET, offsetof(Reader, call), Py_READONLY, NULL},
    {NULL, 0, 0, 0, NULL}
};

static PyType_Slot reader_slots[] = {
    {Py_tp_dealloc, reader_dealloc},
    {Py_tp_call, PyVectorcall_Call},
    {Py_tp_members, reader_members},
    {0, NULL}
};

static PyType_Spec reader_spec = {
    .name = "speedups._fused.Read",
    .basicsize = sizeof(Reader),
    .flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_DISALLOW_INSTANTIATION |
             Py_TPFLAGS_IMMUTABLETYPE | Py_TPFLAGS_HAVE_VECTORCALL,
    .slots = reader_slots
};

static void forget(Cache *cache)
{
    Py_CLEAR(cache->table);
    Py_CLEAR(cache->ring);
    cache->head = 0;
}

static void forget_results(Program *p)
{
    forget(&p->source);
    forget(&p->downstream);
    Py_CLEAR(p->previous_items);
    Py_CLEAR(p->previous_reply);
}

/* Unpublished misses are private to this frame. Keep the persistent dict
   untouched while any score or post can still fail. */
static int stage(PyObject **pending, PyObject *key, PyObject *value)
{
    if (!*pending) {
        *pending = PyDict_New();
        if (!*pending) return -1;
    }
    return PyDict_SetItem(*pending, key, value);
}

/* FIFO admission. A refresh normally keeps its slot. A full batch of
   distinct misses replaces the previous generation in one pass. Both
   the dict and the ring grow only as far as actually admitted keys. */
static int publish(Cache *cache, PyObject *pending, Size capacity)
{
    if (!pending) return 0;
    Size count = PyDict_Size(pending);
    if (!cache->table || count >= capacity) {
        forget(cache);
        if (count <= capacity) {
            cache->ring = PyDict_Keys(pending);
            if (!cache->ring) return -1;
            cache->table = Py_NewRef(pending);
            return 0;
        }
        cache->table = PyDict_New();
        if (!cache->table) return -1;
        cache->ring = PyList_New(0);
        if (!cache->ring) return -1;
    }
    Size pos = 0, skip = count > capacity ? count - capacity : 0;
    PyObject *key, *entry;
    while (PyDict_Next(pending, &pos, &key, &entry)) {
        if (skip) {
            --skip;
            continue;
        }
        if (PyDict_SetItem(cache->table, key, entry) < 0) return -1;
        Size used = PyList_GET_SIZE(cache->ring);
        if (PyDict_Size(cache->table) == used) continue;
        if (used < capacity) {
            if (PyList_Append(cache->ring, key) < 0) return -1;
        } else {
            PyObject *old = PyList_GET_ITEM(cache->ring, cache->head);
            if (PyDict_DelItem(cache->table, old) < 0) return -1;
            if (PyList_SetItem(cache->ring, cache->head, Py_NewRef(key)) < 0) return -1;
            if (++cache->head == used) cache->head = 0;
        }
    }
    return 0;
}

static int unchanged(Program *p, PyObject *id, PyObject *observed)
{
    Size i = PyLong_AsSsize_t(id);
    if (i < 0) return -1;
    PyObject *current = p->values[i];
    return current == observed ? 1 : PyObject_RichCompareBool(current, observed, Py_EQ);
}

/* The source entry is the final integer, (final, index, observed), or
   (final, {index: observed}). Raw scores live only in the post cache. */
static int fresh(Program *p, PyObject *entry)
{
    if (PyTuple_GET_SIZE(entry) == 3)
        return unchanged(p, PyTuple_GET_ITEM(entry, 1), PyTuple_GET_ITEM(entry, 2));
    PyObject *deps = PyTuple_GET_ITEM(entry, 1);
    PyObject *id, *value;
    Size pos = 0;
    while (PyDict_Next(deps, &pos, &id, &value)) {
        int ok = unchanged(p, id, value);
        if (ok <= 0) return ok;
    }
    return 1;
}

static int save_entry(Program *p, Frame *frame, View *v, PyObject *key, PyObject *result)
{
    if (!v->first) return stage(&frame->source, key, result);
    PyObject *entry;
    if (v->deps) {
        entry = PyTuple_Pack(2, result, v->deps);
    } else {
        Size id = PyLong_AsSsize_t(v->first);
        if (id < 0) return -1;
        entry = PyTuple_Pack(3, result, v->first, p->values[id]);
    }
    if (!entry) return -1;
    int rc = stage(&frame->source, key, entry);
    Py_DECREF(entry);
    return rc;
}

/* Return an owned final integer on every successful path. */
static PyObject *post_value(Program *p, Frame *frame, PyObject *score)
{
    if (!frame->direct) {
        PyObject *hit = NULL;
        if (frame->downstream) {
            hit = PyDict_GetItemWithError(frame->downstream, score);
            if (hit) return Py_NewRef(hit);
            if (PyErr_Occurred()) return NULL;
        }
        if (p->downstream.table) {
            hit = PyDict_GetItemWithError(p->downstream.table, score);
            if (hit) return Py_NewRef(hit);
            if (PyErr_Occurred()) return NULL;
        }
    }
    ++frame->posts;
    PyObject *result = PyObject_CallOneArg(p->post, score);
    if (!result) return NULL;
    if (integer(result, "post result") < 0 ||
        (!frame->direct && stage(&frame->downstream, score, result) < 0)) {
        Py_DECREF(result);
        return NULL;
    }
    return result;
}

/* A first() job publishes no stream state. Two bounded direct-mapped caches
   can admit on the spot. A hash collision evicts, never certifies equality.
   A mask aliases fields modulo 64 only to invalidate conservatively. */
enum { FIRST_MAX = 2048 };

typedef struct {
    PyObject *key, *value;       /* item -> final, valid at epoch with these reads */
    uint64_t reads;
    Size epoch;
    PyObject *raw, *final;       /* raw -> final, independent of all fields */
} FirstSlot;

struct First {
    FirstSlot *slots;
    Size capacity, epoch;
    uint64_t changed, recent, ever, reads;
    Reader *spare;
};

static FirstSlot *first_slot(First *job, PyObject *key)
{
    Py_hash_t hash = PyObject_Hash(key);
    if (hash == -1) return NULL;
    Py_uhash_t h = (Py_uhash_t)hash;
    return job->slots + ((h ^ (h >> 11) ^ (h >> 23)) & (job->capacity - 1));
}

static PyObject *first_value(Program *p, First *job, PyObject *key)
{
    FirstSlot *slot = NULL;
    if (job->slots) {
        slot = first_slot(job, key);
        if (!slot) return NULL;
        if (slot->key) {
            /* Frames with no effective change do not advance the epoch.
               Across several changes the cumulative mask over-invalidates. */
            Size age = job->epoch - slot->epoch;
            uint64_t dirty = age <= 1 ? job->recent : job->ever;
            if (!age || !(slot->reads & dirty)) {
                int hit = PyObject_RichCompareBool(key, slot->key, Py_EQ);
                if (hit < 0) return NULL;
                if (hit) {
                    slot->epoch = job->epoch;
                    job->reads |= slot->reads;
                    return Py_NewRef(slot->value);
                }
            }
        }
    }
    View view = {.direct = FIRST_READ};
    PyObject *raw = p->names ? watched_score(p, key, &view, &job->spare)
                             : PyObject_CallOneArg(p->score, key);
    if (!raw) return NULL;
    PyObject *result = NULL;
    if (integer(raw, "score result") < 0) goto done;
    FirstSlot *post = NULL;
    if (job->slots) {
        post = first_slot(job, raw);
        if (!post) goto done;
        if (post->raw) {
            int hit = PyObject_RichCompareBool(raw, post->raw, Py_EQ);
            if (hit < 0) goto done;
            if (hit) result = Py_NewRef(post->final);
        }
    }
    if (!result) {
        result = PyObject_CallOneArg(p->post, raw);
        if (!result) goto done;
        if (integer(result, "post result") < 0) {
            Py_CLEAR(result);
            goto done;
        }
        if (post) {
            Py_XSETREF(post->raw, Py_NewRef(raw));
            Py_XSETREF(post->final, Py_NewRef(result));
        }
    }
    job->reads |= view.bits;
    if (slot) {
        Py_XSETREF(slot->key, Py_NewRef(key));
        Py_XSETREF(slot->value, Py_NewRef(result));
        slot->epoch = job->epoch;
        slot->reads = view.bits;
    }
done:
    Py_DECREF(raw);
    return result;
}

static PyObject *evaluate(Program *p, Frame *frame, PyObject *key)
{
    if (frame->job) return first_value(p, frame->job, key);
    if (frame->source) {
        PyObject *entry = PyDict_GetItemWithError(frame->source, key);
        if (entry) return Py_NewRef(PyLong_CheckExact(entry) ? entry : PyTuple_GET_ITEM(entry, 0));
        if (PyErr_Occurred()) return NULL;
    }
    if (!frame->direct && p->source.table) {
        PyObject *entry = PyDict_GetItemWithError(p->source.table, key);
        if (entry) {
            if (PyLong_CheckExact(entry)) return Py_NewRef(entry);
            int ok = fresh(p, entry);
            if (ok < 0) return NULL;
            if (ok) return Py_NewRef(PyTuple_GET_ITEM(entry, 0));
        } else if (PyErr_Occurred()) return NULL;
    }

    View view = {0};
    view.direct = frame->direct;
    ++frame->evaluations;
    PyObject *raw = p->names ? watched_score(p, key, &view, NULL) : PyObject_CallOneArg(p->score, key);
    PyObject *result = NULL;
    if (raw && integer(raw, "score result") == 0) {
        result = post_value(p, frame, raw);
        if (result && !frame->direct && save_entry(p, frame, &view, key, result) < 0)
            Py_CLEAR(result);
    }
    Py_XDECREF(raw);
    Py_XDECREF(view.deps);
    return result;
}

/* Keep the worst selected position at the root of a k-entry heap. All
   comparisons are between exact arbitrary-width integers. One comparison
   suffices because the later position loses an equal-score tie. */
typedef struct {
    PyObject *value;
    Size pos;
} Winner;

static int worse(Winner a, Winner b)
{
    return PyObject_RichCompareBool(a.value, b.value, a.pos > b.pos ? Py_LE : Py_LT);
}

static void swap(Winner *a, Winner *b)
{
    Winner tmp = *a;
    *a = *b;
    *b = tmp;
}

static int sift(Winner *heap, Size n, Size i)
{
    while (i < n / 2) {
        Size child = 2*i + 1;
        if (child + 1 < n) {
            int next = worse(heap[child+1], heap[child]);
            if (next < 0) return -1;
            child += next;
        }
        int descend = worse(heap[child], heap[i]);
        if (descend <= 0) return descend;
        swap(&heap[i], &heap[child]);
        i = child;
    }
    return 0;
}

static PyObject *ranked(Program *p, Frame *frame, PyObject *items, Size n)
{
    Size k = p->k, used = 0;
    Winner local[SHORT], *heap = local;
    if (k > SHORT) {
        if ((size_t)k > (size_t)PY_SSIZE_T_MAX / sizeof(*heap)) return PyErr_NoMemory();
        heap = PyMem_Malloc((size_t)k * sizeof(*heap));
        if (!heap) return PyErr_NoMemory();
    }
    PyObject *out = NULL;
    for (; used < k; ++used) {
        PyObject *value = evaluate(p, frame, PyTuple_GET_ITEM(items, used));
        if (!value) goto done;
        heap[used] = (Winner){value, used};
    }
    for (Size i = k/2; i > 0; --i)
        if (sift(heap, k, i-1) < 0) goto done;
    for (Size i = k; i < n; ++i) {
        PyObject *value = evaluate(p, frame, PyTuple_GET_ITEM(items, i));
        if (!value) goto done;
        int beats = PyObject_RichCompareBool(value, heap[0].value, Py_GT);
        if (beats <= 0) {
            Py_DECREF(value);
            if (beats < 0) goto done;
            continue;
        }
        Py_DECREF(heap[0].value);
        heap[0] = (Winner){value, i};
        if (sift(heap, k, 0) < 0) goto done;
    }
    for (Size end = k-1; end > 0; --end) {
        swap(heap, heap+end);
        if (sift(heap, end, 0) < 0) goto done;
    }
    out = PyTuple_New(k);
    if (!out) goto done;
    for (Size i = 0; i < k; ++i) {
        PyObject *id = PyLong_FromSsize_t(heap[i].pos);
        if (!id) {
            Py_CLEAR(out);
            goto done;
        }
        PyTuple_SET_ITEM(out, i, id);
    }
done:
    for (Size i = 0; i < used; ++i) Py_DECREF(heap[i].value);
    if (heap != local) PyMem_Free(heap);
    return out;
}

static PyObject *mapped(Program *p, Frame *frame, PyObject *items, Size n)
{
    /* Hold references in untracked scratch until the last Python callback.
       Never call arbitrary Python with a partly initialized output tuple. */
    PyObject *local[SHORT], **values = local, *out = NULL;
    if (n > SHORT) {
        if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(*values)) return PyErr_NoMemory();
        values = PyMem_Malloc((size_t)n * sizeof(*values));
        if (!values) return PyErr_NoMemory();
    }
    Size used = 0;
    for (; used < n; ++used) {
        values[used] = evaluate(p, frame, PyTuple_GET_ITEM(items, used));
        if (!values[used]) goto done;
    }
    out = PyTuple_New(n);
    if (!out) goto done;
    for (Size i = 0; i < n; ++i) PyTuple_SET_ITEM(out, i, values[i]);
    used = 0;
done:
    for (Size i = 0; i < used; ++i) Py_DECREF(values[i]);
    if (values != local) PyMem_Free(values);
    return out;
}

/* When nearly every input missed on the preceding frame, sample this
   frame before deciding whether to pay admission costs. A false prediction
   changes work only. Every bypass evaluates the complete requested result.
   The next regular trial is at most four frames away. */
static int bypass(Program *p, PyObject *items, Size n)
{
    if (!p->adaptive || !p->capacity || !p->source.table ||
        p->bypassed >= 3 || n < 64 || p->inputs < 32 ||
        p->evaluations < p->inputs - p->inputs / 4 ||
        p->posts < p->inputs / 3)
        return 0;
    PyObject *sample = PySet_New(NULL);
    if (!sample) return -1;
    int hits = 0, result = -1;
    for (Size i = 0; i < 16; ++i) {
        PyObject *key = PyTuple_GET_ITEM(items, (n / 16) * i);
        if (PySet_Add(sample, key) < 0) goto done;
        PyObject *entry = PyDict_GetItemWithError(p->source.table, key);
        if (entry) {
            int valid = PyLong_CheckExact(entry) ? 1 : fresh(p, entry);
            if (valid < 0) goto done;
            hits += valid;
        } else if (PyErr_Occurred()) goto done;
        if (hits >= 2 || PySet_GET_SIZE(sample) + 1 < i + 1) {
            result = 0;
            goto done;
        }
    }
    result = 1;
done:
    Py_DECREF(sample);
    return result;
}

static PyObject *apply(PyObject *self, PyObject *const *args, Size argc)
{
    Program *p = (Program *)self;
    if (p->busy || !p->score) {
        PyErr_SetString(PyExc_RuntimeError, "program is already in use");
        return NULL;
    }
    if (argc != 2 || !PyTuple_CheckExact(args[0]) || !PyDict_CheckExact(args[1])) {
        PyErr_SetString(PyExc_TypeError, "expected a plain tuple of items and a plain dict of changes");
        return NULL;
    }
    PyObject *items = args[0], *changes = args[1];
    Size n = PyTuple_GET_SIZE(items), edits = PyDict_Size(changes);
    if (p->k > n) {
        PyErr_SetString(PyExc_ValueError, "k exceeds this frame's length");
        return NULL;
    }
    /* Identity with a previously validated immutable tuple is sufficient.
       Every other input must pass type checks before even value equality. */
    if (items != p->previous_items) {
        for (Size i = 0; i < n; ++i)
            if (integer(PyTuple_GET_ITEM(items, i), "item") < 0) return NULL;
    }
    if (Py_EnterRecursiveCall(" while applying an integer program")) return NULL;
    p->busy = 1;
    Frame frame = {0};
    Undo local[SHORT], *undo = local;
    Size used = 0;
    PyObject *out = NULL;
    if (edits > SHORT) {
        if ((size_t)edits > (size_t)PY_SSIZE_T_MAX / sizeof(*undo)) {
            PyErr_NoMemory();
            goto done;
        }
        undo = PyMem_Malloc((size_t)edits * sizeof(*undo));
        if (!undo) {
            PyErr_NoMemory();
            goto done;
        }
    }
    if (stage_fields(p, changes, undo, edits, &used) < 0) goto done;
    if (!used && p->previous_items && n == PyTuple_GET_SIZE(p->previous_items)) {
        int same = PyObject_RichCompareBool(p->previous_items, items, Py_EQ);
        if (same < 0) goto done;
        if (same) {
            out = Py_NewRef(p->previous_reply);
            p->evaluations = p->posts = 0;
            p->replayed = 1;
            p->bypassed = 0;
            goto done;
        }
    }
    frame.direct = p->capacity ? bypass(p, items, n) : 1;
    if (frame.direct < 0) goto done;
    out = p->k ? ranked(p, &frame, items, n) : mapped(p, &frame, items, n);
    if (!out) goto done;
    /* Retain an ordered frame only if all its distinct keys will be in
       the source cache. Either no eviction is possible, or all n keys
       are distinct misses forming exactly the new full cache. */
    Size prior = p->source.table ? PyDict_Size(p->source.table) : 0;
    Size added = frame.source ? PyDict_Size(frame.source) : 0;
    int keep = !frame.direct && n && n <= p->capacity &&
               (added <= p->capacity - prior || added == p->capacity);
    if (publish(&p->source, frame.source, p->capacity) < 0 ||
        publish(&p->downstream, frame.downstream, p->capacity) < 0) {
        /* Allocation failure in either publication cannot leave half an
           admission visible on a future call. Roll back every field too. */
        forget_results(p);
        Py_CLEAR(out);
        goto done;
    }
    Py_XSETREF(p->previous_items, keep ? Py_NewRef(items) : NULL);
    Py_XSETREF(p->previous_reply, keep ? Py_NewRef(out) : NULL);
    p->inputs = n;
    p->evaluations = frame.evaluations;
    p->posts = frame.posts;
    p->has_frame = 1;
    p->bypassed = p->capacity && frame.direct ? p->bypassed + 1 : 0;
    p->replayed = 0;
done:
    finish_fields(p, undo, used, out != NULL);
    if (undo != local) PyMem_Free(undo);
    Py_XDECREF(frame.source);
    Py_XDECREF(frame.downstream);
    p->busy = 0;
    Py_LeaveRecursiveCall();
    return out;
}

static PyObject *clear(PyObject *self, PyObject *unused)
{
    (void)unused;
    Program *p = (Program *)self;
    if (p->busy || !p->score) {
        PyErr_SetString(PyExc_RuntimeError, "program is already in use");
        return NULL;
    }
    forget_results(p);
    p->has_frame = p->replayed = p->bypassed = 0;
    p->inputs = p->evaluations = p->posts = 0;
    Py_RETURN_NONE;
}

/* Copy only on explicit inspection. Never reveal staged field changes. */
static PyObject *snapshot(PyObject *self, PyObject *unused)
{
    (void)unused;
    Program *p = (Program *)self;
    if (p->busy || !p->score) {
        PyErr_SetString(PyExc_RuntimeError, "program is already in use");
        return NULL;
    }
    if (!p->names) Py_RETURN_NONE;
    p->busy = 1;
    PyObject *out = PyDict_New();
    if (out) {
        Size pos = 0;
        PyObject *name, *id;
        while (PyDict_Next(p->names, &pos, &name, &id)) {
            /* init_fields assigns immutable indices in [0, p->fields). */
            Size i = PyLong_AsSsize_t(id);
            if (i < 0 || PyDict_SetItem(out, name, p->values[i]) < 0) {
                Py_CLEAR(out);
                break;
            }
        }
    }
    p->busy = 0;
    return out;
}

static PyObject *stats(PyObject *self, PyObject *unused)
{
    (void)unused;
    Program *p = (Program *)self;
    const char *mode = !p->has_frame ? "empty" : p->replayed ? "replay" :
                       p->capacity && !p->bypassed ? "reuse" : "direct";
    return Py_BuildValue("(nnns)", p->inputs, p->evaluations, p->posts, mode);
}

static int program_traverse(PyObject *self, visitproc visit, void *arg)
{
    Program *p = (Program *)self;
    Py_VISIT((PyObject *)Py_TYPE(self));
    Py_VISIT(p->score);
    Py_VISIT(p->post);
    Py_VISIT(p->reader_type);
    Py_VISIT(p->names);
    Py_VISIT(p->previous_items);
    Py_VISIT(p->previous_reply);
    Py_VISIT(p->source.table);
    Py_VISIT(p->source.ring);
    Py_VISIT(p->downstream.table);
    Py_VISIT(p->downstream.ring);
    /* p->values contains only exact, non-container Python ints. */
    return 0;
}

static int program_release(PyObject *self)
{
    Program *p = (Program *)self;
    p->busy = 1;
    forget_results(p);
    Py_CLEAR(p->names);
    while (p->fields) Py_DECREF(p->values[--p->fields]);
    PyMem_Free(p->values);
    p->values = NULL;
    Py_CLEAR(p->reader_type);
    Py_CLEAR(p->score);
    Py_CLEAR(p->post);
    return 0;
}

static void program_dealloc(PyObject *self)
{
    PyTypeObject *type = Py_TYPE(self);
    PyObject_GC_UnTrack(self);
    program_release(self);
    PyObject_GC_Del(self);
    Py_DECREF(type);
}

static PyMethodDef program_methods[] = {
    {"apply", (PyCFunction)(void (*)(void))apply, METH_FASTCALL, "Evaluate a complete frame."},
    {"clear", clear, METH_NOARGS, "Forget derived results, preserving field values."},
    {"fields", snapshot, METH_NOARGS, "Copy current fields outside an active call."},
    {"stats", stats, METH_NOARGS, "Last successful input, score and post counts and mode."},
    {NULL, NULL, 0, NULL}
};

static PyType_Slot program_slots[] = {
    {Py_tp_dealloc, program_dealloc},
    {Py_tp_traverse, program_traverse},
    {Py_tp_clear, program_release},
    {Py_tp_methods, program_methods},
    {0, NULL}
};

static PyType_Spec program_spec = {
    .name = "speedups._fused.Program",
    .basicsize = sizeof(Program),
    .flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC |
             Py_TPFLAGS_IMMUTABLETYPE | Py_TPFLAGS_DISALLOW_INSTANTIATION,
    .slots = program_slots
};

static PyObject *make(PyObject *module, PyObject *args)
{
    PyObject *score, *post, *initial, *k, *capacity, *adaptive = Py_False;
    if (!PyArg_UnpackTuple(args, "make", 5, 6, &score, &post, &initial, &k, &capacity, &adaptive))
        return NULL;
    if (!PyBool_Check(adaptive)) {
        PyErr_SetString(PyExc_TypeError, "adaptive must be a boolean");
        return NULL;
    }
    if (!PyCallable_Check(score) || !PyCallable_Check(post)) {
        PyErr_SetString(PyExc_TypeError, "score and post must be callable");
        return NULL;
    }
    Size count = 0, cap;
    if ((k != Py_None && limit(k, 1, &count) < 0) || limit(capacity, 0, &cap) < 0)
        return NULL;
    ModuleState *state = PyModule_GetState(module);
    if (!state || !state->program_type || !state->reader_type) {
        PyErr_SetString(PyExc_RuntimeError, "extension type state is unavailable");
        return NULL;
    }
    /* Generic allocation zeroes the slots and tracks this GC-enabled type. */
    Program *p = (Program *)PyType_GenericAlloc((PyTypeObject *)state->program_type, 0);
    if (!p) return NULL;
    p->score = Py_NewRef(score);
    p->post = Py_NewRef(post);
    p->reader_type = Py_NewRef(state->reader_type);
    p->k = count;
    p->capacity = cap;
    p->adaptive = adaptive == Py_True;
    if (init_fields(p, initial) < 0) {
        Py_DECREF(p);
        return NULL;
    }
    return (PyObject *)p;
}

/* Both initial and frame edits are exact tuples of name/value pairs. The
   immutable payload pins the borrowed values. No callback can reach the
   private array or the name-to-index dict through its reader. */
static int first_pair(PyObject *pair)
{
    if (PyTuple_CheckExact(pair) && PyTuple_GET_SIZE(pair) == 2) return 0;
    PyErr_SetString(PyExc_TypeError, "expected a plain pair");
    return -1;
}

static int first_fields(Program *p, PyObject *pairs, Size *seen,
                        Size frame, First *job)
{
    uint64_t touched = 0;
    for (Size i = 0; i < PyTuple_GET_SIZE(pairs); ++i) {
        PyObject *pair = PyTuple_GET_ITEM(pairs, i);
        if (first_pair(pair) < 0) return -1;
        PyObject *name = PyTuple_GET_ITEM(pair, 0);
        PyObject *value = PyTuple_GET_ITEM(pair, 1);
        if (integer(value, "field value") < 0) return -1;
        if (!frame) {
            if (field_name(name) < 0) return -1;
            PyObject *id = PyLong_FromSsize_t(i);
            if (!id) return -1;
            int rc = PyDict_SetItem(p->names, name, id);
            Py_DECREF(id);
            if (rc < 0) return -1;
            if (PyDict_Size(p->names) != i + 1) goto duplicate;
            p->values[i] = value;
        } else {
            PyObject *id = field_index(p, name);
            if (!id) return -1;
            Size index = PyLong_AsSsize_t(id);
            if (index < 0) return -1;
            uint64_t bit = UINT64_C(1) << (index & 63);
            if (seen) {
                if (seen[index] == frame) goto duplicate;
                seen[index] = frame;
            } else {
                if (touched & bit) goto duplicate;
                touched |= bit;
            }
            int same = PyObject_RichCompareBool(value, p->values[index], Py_EQ);
            if (same < 0) return -1;
            if (!same) {
                p->values[index] = value;
                job->changed |= bit;
            }
        }
    }
    return 0;
duplicate:
    PyErr_SetString(PyExc_ValueError, "duplicate field name");
    return -1;
}

static PyObject *first(PyObject *module, PyObject *const *args, Size argc)
{
    if (argc != 4 || !PyCallable_Check(args[0]) || !PyCallable_Check(args[1])) {
        PyErr_SetString(PyExc_TypeError, "expected first(score, post, k, payload)");
        return NULL;
    }
    if (integer(args[2], "k") < 0 || first_pair(args[3]) < 0) return NULL;
    Size k = PyLong_AsSsize_t(args[2]);
    if (k < 0) {
        if (!PyErr_Occurred()) PyErr_SetString(PyExc_ValueError, "negative k");
        return NULL;
    }
    PyObject *initial = PyTuple_GET_ITEM(args[3], 0);
    PyObject *frames = PyTuple_GET_ITEM(args[3], 1);
    if (!PyTuple_CheckExact(initial) || !PyTuple_CheckExact(frames)) {
        PyErr_SetString(PyExc_TypeError, "expected plain tuples of fields and frames");
        return NULL;
    }
    ModuleState *state = PyModule_GetState(module);
    if (!state || !state->reader_type) {
        PyErr_SetString(PyExc_RuntimeError, "extension type state is unavailable");
        return NULL;
    }
    if (Py_EnterRecursiveCall(" while running a first integer job")) return NULL;
    /* Stack-local view of the common scorer and ranking machinery.
       Never exposed as a Python object. No persistent Program is created. */
    Program p = {0};
    p.score = args[0];
    p.post = args[1];
    p.reader_type = Py_NewRef(state->reader_type);
    p.k = k;
    p.fields = PyTuple_GET_SIZE(initial);
    First job = {0};
    Frame frame = {.job = &job};
    Size *seen = NULL;
    Size count = PyTuple_GET_SIZE(frames), used = 0, positions = 0;
    PyObject **answers = NULL, *last = NULL, *out = NULL;
    if (p.fields) {
        p.names = PyDict_New();
        if (!p.names) goto done;
        if ((size_t)p.fields > (size_t)PY_SSIZE_T_MAX / sizeof(*p.values)) goto memory;
        p.values = PyMem_Malloc((size_t)p.fields * sizeof(*p.values));
        if (!p.values) goto memory;
        if (p.fields > 64) {
            if ((size_t)p.fields > (size_t)PY_SSIZE_T_MAX / sizeof(*seen)) goto memory;
            seen = PyMem_Calloc((size_t)p.fields, sizeof(*seen));
            if (!seen) goto memory;
        }
        if (first_fields(&p, initial, seen, 0, &job) < 0) goto done;
    }
    for (Size i = 0; i < count; ++i) {
        PyObject *pair = PyTuple_GET_ITEM(frames, i);
        if (first_pair(pair) < 0) goto done;
        PyObject *items = PyTuple_GET_ITEM(pair, 1);
        if (!PyTuple_CheckExact(items) || !PyTuple_CheckExact(PyTuple_GET_ITEM(pair, 0))) {
            PyErr_SetString(PyExc_TypeError, "expected plain tuples of changes and items");
            goto done;
        }
        Size n = PyTuple_GET_SIZE(items);
        if (n < k) {
            PyErr_SetString(PyExc_ValueError, "k exceeds this frame's length");
            goto done;
        }
        if (positions < FIRST_MAX)
            positions += n < FIRST_MAX - positions ? n : FIRST_MAX - positions;
    }
    if (count) {
        if ((size_t)count > (size_t)PY_SSIZE_T_MAX / sizeof(*answers)) goto memory;
        answers = PyMem_Malloc((size_t)count * sizeof(*answers));
        if (!answers) goto memory;
    }
    if (positions >= 8) {
        Size capacity = 8;
        while (capacity < positions) capacity *= 2;
        job.slots = PyMem_Calloc((size_t)capacity, sizeof(*job.slots));
        if (!job.slots) goto memory;
        job.capacity = capacity;
    }
    for (; used < count; ++used) {
        if ((used & 255) == 255 && PyErr_CheckSignals() < 0) goto done;
        PyObject *pair = PyTuple_GET_ITEM(frames, used);
        PyObject *items = PyTuple_GET_ITEM(pair, 1);
        Size n = PyTuple_GET_SIZE(items);
        job.changed = 0;
        if (first_fields(&p, PyTuple_GET_ITEM(pair, 0), seen, used + 1, &job) < 0)
            goto done;
        if (job.changed) {
            ++job.epoch;
            job.recent = job.changed;  /* retain through subsequent no-op frames */
            job.ever |= job.changed;
        }
        for (Size i = 0; i < n; ++i)
            if (integer(PyTuple_GET_ITEM(items, i), "item") < 0) goto done;
        if (last && !(job.reads & job.changed) && n == PyTuple_GET_SIZE(last)) {
            int same = PyObject_RichCompareBool(last, items, Py_EQ);
            if (same < 0) goto done;
            if (same) {
                answers[used] = Py_NewRef(answers[used-1]);
                continue;
            }
        }
        last = items;
        job.reads = 0;
        answers[used] = k ? ranked(&p, &frame, items, n) : mapped(&p, &frame, items, n);
        if (!answers[used]) goto done;
    }
    out = PyTuple_New(count);
    if (!out) goto done;
    for (Size i = 0; i < count; ++i) PyTuple_SET_ITEM(out, i, answers[i]);
    used = 0;
    goto done;
memory:
    PyErr_NoMemory();
done:
    while (used) Py_DECREF(answers[--used]);
    PyMem_Free(answers);
    for (Size i = 0; i < job.capacity; ++i) {
        FirstSlot *s = &job.slots[i];
        Py_XDECREF(s->key);
        Py_XDECREF(s->value);
        Py_XDECREF(s->raw);
        Py_XDECREF(s->final);
    }
    PyMem_Free(job.slots);
    Py_XDECREF(job.spare);
    PyMem_Free(seen);
    PyMem_Free(p.values);
    Py_XDECREF(p.names);
    Py_DECREF(p.reader_type);
    Py_LeaveRecursiveCall();
    return out;
}

/* Stateless unary map. A direct call observes each item in order. Only a
   homogeneous tuple of exact primitive keys can skip duplicate evaluations.
   The inputs pin keys. The output scratch owns every successful result, so
   a memo slot borrows both references and has no cleanup obligations. */
typedef struct {
    PyObject *key, *answer;
} MapSlot;

enum { MAP_BLOCK = 1024, MAP_LIMIT = 4096, MAP_PROBES = 8 };

static int map_keys(PyObject *items, Size n)
{
    if (n < 16) return 0;
    PyTypeObject *kind = Py_TYPE(PyTuple_GET_ITEM(items, 0));
    if (kind != &PyLong_Type && kind != &PyUnicode_Type && kind != &PyBytes_Type)
        return 0;
    for (Size i = 1; i < n; ++i)
        if (Py_TYPE(PyTuple_GET_ITEM(items, i)) != kind) return 0;
    return 1;
}

/* Sample only keys. A distribution change can be noticed even after an
   all-distinct prefix. Missed repetitions cost calls, never correctness. */
static int map_repeats(PyObject *items, Size base, Size width)
{
    if (width < 16) return 0;
    unsigned short seen[128] = {0};  /* one plus relative offset in this block */
    Size count = width >= 512 ? 64 : width >= 128 ? 32 : width >= 48 ? 16 : 8;
    for (Size i = 0; i < count; ++i) {
        Size offset = i < 4 ? i : i * width / count;
        PyObject *key = PyTuple_GET_ITEM(items, base + offset);
        Py_hash_t hash = PyObject_Hash(key);
        if (hash == -1) return -1;
        Py_uhash_t h = (Py_uhash_t)hash;
        Size start = (Size)((h ^ (h >> 7) ^ (h >> 17)) & 127);
        for (Size j = 0; j < 4; ++j) {
            unsigned short *slot = &seen[(start+j) & 127];
            if (!*slot) {
                *slot = (unsigned short)(offset+1);
                break;
            }
            PyObject *prior = PyTuple_GET_ITEM(items, base + *slot - 1);
            if (prior == key) return 1;
            int same = PyObject_RichCompareBool(prior, key, Py_EQ);
            if (same) return same;  /* -1 on error */
        }
    }
    return 0;
}

/* Probe at most eight slots even for adversarial integer hash collisions.
   Each matching key must compare equal before its answer can be reused. */
static MapSlot *map_lookup(MapSlot *slots, Size mask, PyObject *key, PyObject **hit)
{
    Py_hash_t hash = PyObject_Hash(key);
    if (hash == -1) return NULL;
    Py_uhash_t h = (Py_uhash_t)hash;
    Size start = (Size)((h ^ (h >> 12) ^ (h >> 23)) & (Py_uhash_t)mask);
    for (Size j = 0; j < MAP_PROBES; ++j) {
        MapSlot *slot = &slots[(start+j) & mask];
        if (!slot->key) return slot;
        int same = slot->key == key ? 1 : PyObject_RichCompareBool(slot->key, key, Py_EQ);
        if (same < 0) return NULL;
        if (same) {
            *hit = slot->answer;
            return slot;
        }
    }
    return &slots[start];
}

static PyObject *map_once(PyObject *module, PyObject *const *args, Size argc)
{
    (void)module;
    if (argc != 2 || !PyTuple_CheckExact(args[1]) || !PyCallable_Check(args[0])) {
        PyErr_SetString(PyExc_TypeError, "expected map_once(function, items) with a plain tuple");
        return NULL;
    }
    PyObject *function = args[0], *items = args[1];
    Size n = PyTuple_GET_SIZE(items);
    if (!n) return PyTuple_New(0);
    if (Py_EnterRecursiveCall(" while evaluating map_once")) return NULL;
    PyObject *local[SHORT], **values = local, *out = NULL;
    MapSlot *slots = NULL;
    Size used = 0, mask = 0;
    if (n > SHORT) {
        if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(*values)) goto memory;
        values = PyMem_Malloc((size_t)n * sizeof(*values));
        if (!values) goto memory;
    }
    int eligible = map_keys(items, n);
    int keep = 0;
    while (used < n) {
        if (used && PyErr_CheckSignals() < 0) goto done;
        Size width = n - used < MAP_BLOCK ? n - used : MAP_BLOCK;
        Size end = used + width;
        int cache = keep;
        if (eligible && !keep) cache = map_repeats(items, used, width);
        if (cache < 0) goto done;
        if (!cache) {
            for (; used < end; ++used) {
                values[used] = PyObject_CallOneArg(function, PyTuple_GET_ITEM(items, used));
                if (!values[used]) goto failed;
            }
            continue;
        }
        if (!slots) {
            Size capacity = 32;
            while (capacity < n && capacity < MAP_LIMIT) capacity *= 2;
            slots = PyMem_Calloc((size_t)capacity, sizeof(*slots));
            if (!slots) goto memory;
            mask = capacity - 1;
        }
        Size hits = 0;
        for (; used < end; ++used) {
            PyObject *key = PyTuple_GET_ITEM(items, used);
            if (used && PyTuple_GET_ITEM(items, used-1) == key) {
                values[used] = Py_NewRef(values[used-1]);
                ++hits;
                continue;
            }
            PyObject *hit = NULL;
            MapSlot *slot = map_lookup(slots, mask, key, &hit);
            if (!slot) goto done;
            if (hit) {
                values[used] = Py_NewRef(hit);
                ++hits;
            } else {
                PyObject *answer = PyObject_CallOneArg(function, key);
                if (!answer) goto failed;
                values[used] = answer;
                *slot = (MapSlot){key, answer};
            }
        }
        keep = hits * 4 >= width;
    }

    /* No Python callback can see a partially initialized output tuple. */
    out = PyTuple_New(n);
    if (!out) goto done;
    for (Size i = 0; i < n; ++i) PyTuple_SET_ITEM(out, i, values[i]);
    used = 0;
    goto done;
failed:
    if (PyErr_ExceptionMatches(PyExc_StopIteration))
        PyErr_SetString(PyExc_RuntimeError, "callback raised StopIteration");
    goto done;
memory:
    PyErr_NoMemory();
done:
    PyMem_Free(slots);
    while (used) Py_DECREF(values[--used]);
    if (values != local) PyMem_Free(values);
    Py_LeaveRecursiveCall();
    return out;
}

/* The first table borrows its keys from items and both tables borrow their
   answers from the output scratch. Only the second table owns key references.
   A hit in the first table skips the entire pure composition. */
enum { STAGE_SAMPLE = 64 };

typedef struct {
    PyObject *key, *answer;
    Py_uhash_t hash;
} StageSlot;

/* Exact primitive intermediates may have mixed types. Keep four neighbors
   per bucket. Type equality precedes comparison, even for bytes and str. */
static StageSlot *stage_lookup(StageSlot *slots, Size mask, PyObject *key,
                               Py_uhash_t hash, PyObject **hit)
{
    Size start = (Size)(hash & (Py_uhash_t)mask) & ~(Size)3;
    for (Size j = 0; j < 4; ++j) {
        StageSlot *s = &slots[start + j];
        if (!s->key) return s;
        if (hash != s->hash || Py_TYPE(s->key) != Py_TYPE(key)) continue;
        int same = s->key == key ? 1 : PyObject_RichCompareBool(s->key, key, Py_EQ);
        if (same < 0) return NULL;
        if (same) {
            *hit = s->answer;
            return s;
        }
    }
    return &slots[hash & (Py_uhash_t)mask];
}

static PyObject *map_stages(PyObject *module, PyObject *const *args, Size argc)
{
    (void)module;
    if (argc != 3 || !PyCallable_Check(args[0]) || !PyCallable_Check(args[1]) ||
        !PyTuple_CheckExact(args[2])) {
        PyErr_SetString(PyExc_TypeError, "expected map_stages(prepare, finish, items) with a plain tuple");
        return NULL;
    }
    PyObject *prepare = args[0], *finish = args[1], *items = args[2];
    Size n = PyTuple_GET_SIZE(items);
    if (!n) return PyTuple_New(0);
    if (Py_EnterRecursiveCall(" while evaluating map_stages")) return NULL;
    PyObject *local[SHORT], **values = local, *out = NULL;
    MapSlot *source = NULL;
    StageSlot probe[STAGE_SAMPLE] = {0}, *second = probe;
    Size used = 0, mask = STAGE_SAMPLE - 1, capacity = STAGE_SAMPLE;
    if (n > SHORT) {
        if ((size_t)n > (size_t)PY_SSIZE_T_MAX / sizeof(*values)) goto memory;
        values = PyMem_Malloc((size_t)n * sizeof(*values));
        if (!values) goto memory;
    }
    while (capacity < n && capacity < MAP_LIMIT) capacity *= 2;
    int eligible = map_keys(items, n);
    int cache = 0, active = 0, crowded = 0;
    while (used < n) {
        if (used && PyErr_CheckSignals() < 0) goto done;
        Size width = n - used < MAP_BLOCK ? n - used : MAP_BLOCK;
        Size start = used, end = used + width;
        if (eligible && !cache) cache = map_repeats(items, start, width);
        if (cache < 0) goto done;
        if (cache && !source) {
            source = PyMem_Calloc((size_t)capacity, sizeof(*source));
            if (!source) goto memory;
        }
        Size saved = 0, merged = 0;
        for (; used < end; ++used) {
            PyObject *key = PyTuple_GET_ITEM(items, used), *hit = NULL;
            MapSlot *first = NULL;
            if (cache) {
                if (used && PyTuple_GET_ITEM(items, used - 1) == key) {
                    values[used] = Py_NewRef(values[used-1]);
                    ++saved;
                    continue;
                }
                first = map_lookup(source, capacity - 1, key, &hit);
                if (!first) goto done;
                if (hit) {
                    values[used] = Py_NewRef(hit);
                    ++saved;
                    continue;
                }
            }
            /* Never look ahead into prepare. The current finish must succeed
               before the next input can reach either callback. */
            PyObject *raw = PyObject_CallOneArg(prepare, key);
            if (!raw) goto failed;
            StageSlot *slot = NULL;
            Py_uhash_t h = 0;
            Size offset = used - start;
            if (n > 1 && (active || offset < STAGE_SAMPLE || !(offset & 15)) &&
                (PyLong_CheckExact(raw) || PyUnicode_CheckExact(raw) || PyBytes_CheckExact(raw))) {
                Py_hash_t hash = PyObject_Hash(raw);
                if (hash == -1) {
                    Py_DECREF(raw);
                    goto done;
                }
                h = (Py_uhash_t)hash;
                /* Fold higher bits into the 64-slot probe before growing. */
                h ^= (h >> 6) ^ (h >> 12) ^ (h >> 23);
                slot = stage_lookup(second, mask, raw, h, &hit);
                if (!slot) {
                    Py_DECREF(raw);
                    goto done;
                }
            }
            PyObject *answer;
            if (hit) {
                Py_DECREF(raw);
                ++merged;
                active = 1;
                if (second == probe && crowded && capacity > STAGE_SAMPLE) {
                    StageSlot *large = PyMem_Calloc((size_t)capacity, sizeof(*large));
                    if (!large) goto memory;
                    mask = capacity - 1;
                    /* Extra hash bits split each old four-slot bucket into
                       disjoint buckets. No destination can receive over four. */
                    for (Size i = 0; i < STAGE_SAMPLE; ++i) {
                        if (!probe[i].key) continue;
                        Size j = (Size)(probe[i].hash & (Py_uhash_t)mask) & ~(Size)3;
                        Size pos = j;
                        while (pos < j + 4 && large[pos].key) ++pos;
                        if (pos < j + 4) large[pos] = probe[i];
                        else Py_DECREF(probe[i].key);
                    }
                    second = large;
                }
                answer = Py_NewRef(hit);
            } else {
                answer = PyObject_CallOneArg(finish, raw);
                if (answer && slot) {
                    if (slot->key) {
                        crowded = 1;
                        Py_DECREF(slot->key);
                    }
                    *slot = (StageSlot){raw, answer, h};  /* transfer raw */
                } else {
                    Py_DECREF(raw);
                }
                if (!answer) goto failed;
            }
            values[used] = answer;
            if (first) *first = (MapSlot){key, answer};
        }
        cache = saved * 4 >= width;
        active = merged * 4 >= width - saved;
    }
    out = PyTuple_New(n);
    if (!out) goto done;
    for (Size i = 0; i < n; ++i) PyTuple_SET_ITEM(out, i, values[i]);
    used = 0;
    goto done;
failed:
    if (PyErr_ExceptionMatches(PyExc_StopIteration))
        PyErr_SetString(PyExc_RuntimeError, "callback raised StopIteration");
    goto done;
memory:
    PyErr_NoMemory();
done:
    PyMem_Free(source);
    for (Size i = 0; i <= mask; ++i) Py_XDECREF(second[i].key);
    if (second != probe) PyMem_Free(second);
    while (used) Py_DECREF(values[--used]);
    if (values != local) PyMem_Free(values);
    Py_LeaveRecursiveCall();
    return out;
}

static PyMethodDef module_methods[] = {
    {"map_stages", (PyCFunction)(void (*)(void))map_stages, METH_FASTCALL,
     "Compose two pure functions over one tuple."},
    {"map_once", (PyCFunction)(void (*)(void))map_once, METH_FASTCALL, "Map a pure unary function over one tuple."},
    {"first", (PyCFunction)(void (*)(void))first, METH_FASTCALL, "Evaluate a complete integer job."},
    {"make", make, METH_VARARGS, "Create a checked integer program."},
    {NULL, NULL, 0, NULL}
};

static int initialize(PyObject *module)
{
    ModuleState *state = PyModule_GetState(module);
    PyObject *reader = PyType_FromSpec(&reader_spec);
    if (!reader) return -1;
    PyObject *program = PyType_FromSpec(&program_spec);
    if (!program) {
        Py_DECREF(reader);
        return -1;
    }
    Py_XSETREF(state->reader_type, reader);
    Py_XSETREF(state->program_type, program);
    return 0;
}

static int module_traverse(PyObject *module, visitproc visit, void *arg)
{
    ModuleState *state = PyModule_GetState(module);
    if (state) {
        Py_VISIT(state->program_type);
        Py_VISIT(state->reader_type);
    }
    return 0;
}

static int module_clear(PyObject *module)
{
    ModuleState *state = PyModule_GetState(module);
    if (state) {
        Py_CLEAR(state->program_type);
        Py_CLEAR(state->reader_type);
    }
    return 0;
}

static void module_free(void *module)
{
    module_clear((PyObject *)module);
}

static PyModuleDef_Slot module_slots[] = {
    {Py_mod_exec, initialize},
#if PY_VERSION_HEX >= 0x030C0000
    {Py_mod_multiple_interpreters, Py_MOD_PER_INTERPRETER_GIL_SUPPORTED},
#endif
    {0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    .m_name = "_fused",
    .m_doc = "Checked integer programs with bounded dependency-aware reuse.",
    .m_size = sizeof(ModuleState),
    .m_methods = module_methods,
    .m_slots = module_slots,
    .m_traverse = module_traverse,
    .m_clear = module_clear,
    .m_free = module_free,
};

PyMODINIT_FUNC PyInit__fused(void)
{
    return PyModuleDef_Init(&module);
}
